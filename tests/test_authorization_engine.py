import csv
import tempfile
import unittest
from pathlib import Path

from sihoe.logging.event_logger import AuthorizationEventLogger
from sihoe.models.states import AuthorizationState, Protocol
from sihoe.rules.authorization_engine import AuthorizationEngine
from sihoe.rules.resource_verifier import ManualResourceVerifier
from sihoe.vision.temporal_stabilizer import ConsecutiveFrameStabilizer


COMPLETE_PPE = {"person": True, "helmet": True, "boots": True}


class AuthorizationEngineTests(unittest.TestCase):
    def setUp(self):
        self.engine = AuthorizationEngine()

    def test_without_person(self):
        result = self.engine.evaluate(
            Protocol.MANTENIMIENTO,
            {"person": False, "helmet": True, "boots": True},
            False,
        )
        self.assertEqual(result.state, AuthorizationState.NO_IDENTIFICADO)

    def test_person_without_ppe(self):
        result = self.engine.evaluate(
            Protocol.MANTENIMIENTO,
            {"person": True, "helmet": False, "boots": False},
            False,
        )
        self.assertEqual(result.state, AuthorizationState.EPP_INCOMPLETO)
        self.assertEqual(result.missing, ("casco", "botas"))

    def test_complete_ppe(self):
        result = self.engine.evaluate(Protocol.MANTENIMIENTO, COMPLETE_PPE, False)
        self.assertTrue(result.person and result.helmet and result.boots)
        self.assertNotEqual(result.state, AuthorizationState.EPP_INCOMPLETO)

    def test_missing_specific_resource(self):
        result = self.engine.evaluate(Protocol.MANTENIMIENTO, COMPLETE_PPE, False)
        self.assertEqual(result.state, AuthorizationState.RECURSOS_INCOMPLETOS)

    def test_maintenance_authorization(self):
        result = self.engine.evaluate(Protocol.MANTENIMIENTO, COMPLETE_PPE, True)
        self.assertEqual(result.state, AuthorizationState.AUTORIZADO)
        self.assertEqual(result.protocol.resource_key, "toolbox")

    def test_welding_authorization(self):
        result = self.engine.evaluate(Protocol.SOLDADURA, COMPLETE_PPE, True)
        self.assertEqual(result.state, AuthorizationState.AUTORIZADO)
        self.assertEqual(result.protocol.resource_key, "welding_helmet")

    def test_transition_to_authorized(self):
        blocked = self.engine.evaluate(Protocol.MANTENIMIENTO, COMPLETE_PPE, False)
        authorized = self.engine.evaluate(Protocol.MANTENIMIENTO, COMPLETE_PPE, True)
        self.assertEqual(blocked.state, AuthorizationState.RECURSOS_INCOMPLETOS)
        self.assertEqual(authorized.state, AuthorizationState.AUTORIZADO)


class StabilizerTests(unittest.TestCase):
    def test_requires_consecutive_positive_frames(self):
        stabilizer = ConsecutiveFrameStabilizer(required_frames=3)
        labels = {"person", "helmet", "boots"}
        self.assertFalse(stabilizer.update(labels)["person"])
        self.assertFalse(stabilizer.update(labels)["person"])
        self.assertTrue(stabilizer.update(labels)["person"])
        self.assertFalse(stabilizer.update(set())["person"])


class ManualResourceVerifierTests(unittest.TestCase):
    def test_protocol_resources_are_independent(self):
        verifier = ManualResourceVerifier()
        verifier.toggle(Protocol.MANTENIMIENTO)
        self.assertTrue(verifier.is_confirmed(Protocol.MANTENIMIENTO))
        self.assertFalse(verifier.is_confirmed(Protocol.SOLDADURA))
        self.assertEqual(verifier.verification_mode, "MANUAL_MVP")


class EventLoggerTests(unittest.TestCase):
    def test_authorized_logging_has_no_frame_duplicates(self):
        engine = AuthorizationEngine()
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "events.csv"
            logger = AuthorizationEventLogger(path)
            blocked = engine.evaluate(Protocol.MANTENIMIENTO, COMPLETE_PPE, False)
            authorized = engine.evaluate(Protocol.MANTENIMIENTO, COMPLETE_PPE, True)

            self.assertFalse(logger.observe(blocked, "MANUAL_MVP"))
            self.assertTrue(logger.observe(authorized, "MANUAL_MVP"))
            self.assertFalse(logger.observe(authorized, "MANUAL_MVP"))

            with path.open(newline="", encoding="utf-8") as handle:
                rows = list(csv.DictReader(handle))
            self.assertEqual(len(rows), 1)
            self.assertEqual(rows[0]["protocol"], "MANTENIMIENTO")
            self.assertEqual(rows[0]["state"], "AUTORIZADO")
            self.assertEqual(rows[0]["verification_mode"], "MANUAL_MVP")


if __name__ == "__main__":
    unittest.main()
