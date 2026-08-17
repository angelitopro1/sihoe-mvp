import csv
import tempfile
import unittest
from pathlib import Path

from sihoe.feedback.sound import SoundFeedback
from sihoe.logging.event_logger import AuthorizationEventLogger
from sihoe.models.states import AuthorizationState, Protocol
from sihoe.rules.authorization_engine import AuthorizationEngine
from sihoe.rules.resource_verifier import ManualResourceVerifier
from sihoe.vision.temporal_stabilizer import ConsecutiveFrameStabilizer


COMPLETE_PPE = {"person": True, "helmet": True, "boots": True}
NO_RESOURCES = {"toolbox": False, "welding_helmet": False}


class AuthorizationEngineTests(unittest.TestCase):
    def setUp(self):
        self.engine = AuthorizationEngine()

    def test_without_person(self):
        result = self.engine.evaluate(
            Protocol.MANTENIMIENTO,
            {"person": False, "helmet": True, "boots": True},
            NO_RESOURCES,
        )
        self.assertEqual(result.state, AuthorizationState.NO_IDENTIFICADO)

    def test_person_without_ppe(self):
        result = self.engine.evaluate(
            Protocol.MANTENIMIENTO,
            {"person": True, "helmet": False, "boots": False},
            NO_RESOURCES,
        )
        self.assertEqual(result.state, AuthorizationState.EPP_INCOMPLETO)
        self.assertEqual(result.missing, ("casco", "botas"))

    def test_complete_ppe(self):
        result = self.engine.evaluate(Protocol.MANTENIMIENTO, COMPLETE_PPE, NO_RESOURCES)
        self.assertTrue(result.person and result.helmet and result.boots)
        self.assertNotEqual(result.state, AuthorizationState.EPP_INCOMPLETO)

    def test_missing_specific_resource(self):
        result = self.engine.evaluate(Protocol.MANTENIMIENTO, COMPLETE_PPE, NO_RESOURCES)
        self.assertEqual(result.state, AuthorizationState.RECURSOS_INCOMPLETOS)

    def test_maintenance_authorization(self):
        result = self.engine.evaluate(
            Protocol.MANTENIMIENTO,
            COMPLETE_PPE,
            {"toolbox": True, "welding_helmet": False},
        )
        self.assertEqual(result.state, AuthorizationState.AUTORIZADO)
        self.assertEqual(result.protocol.resource_key, "toolbox")

    def test_welding_authorization(self):
        result = self.engine.evaluate(
            Protocol.SOLDADURA,
            COMPLETE_PPE,
            {"toolbox": False, "welding_helmet": True},
        )
        self.assertEqual(result.state, AuthorizationState.AUTORIZADO)
        self.assertEqual(result.protocol.resource_key, "welding_helmet")

    def test_transition_to_authorized(self):
        blocked = self.engine.evaluate(Protocol.MANTENIMIENTO, COMPLETE_PPE, NO_RESOURCES)
        authorized = self.engine.evaluate(
            Protocol.MANTENIMIENTO,
            COMPLETE_PPE,
            {"toolbox": True, "welding_helmet": False},
        )
        self.assertEqual(blocked.state, AuthorizationState.RECURSOS_INCOMPLETOS)
        self.assertEqual(authorized.state, AuthorizationState.AUTORIZADO)

    def test_maintenance_does_not_authorize_without_toolbox(self):
        result = self.engine.evaluate(
            Protocol.MANTENIMIENTO,
            COMPLETE_PPE,
            {"toolbox": False, "welding_helmet": True},
        )
        self.assertEqual(result.state, AuthorizationState.RECURSOS_INCOMPLETOS)

    def test_welding_does_not_authorize_without_welding_helmet(self):
        result = self.engine.evaluate(
            Protocol.SOLDADURA,
            COMPLETE_PPE,
            {"toolbox": True, "welding_helmet": False},
        )
        self.assertEqual(result.state, AuthorizationState.RECURSOS_INCOMPLETOS)

    def test_welding_does_not_authorize_with_construction_helmet_and_boots_only(self):
        visual = {"person": True, "helmet": True, "boots": True}
        result = self.engine.evaluate(Protocol.SOLDADURA, visual, NO_RESOURCES)
        self.assertEqual(result.state, AuthorizationState.RECURSOS_INCOMPLETOS)
        self.assertIn("mascara de soldar", result.missing)

    def test_protocol_change_recalculates_against_the_correct_resource(self):
        resources = {"toolbox": True, "welding_helmet": False}
        maintenance = self.engine.evaluate(Protocol.MANTENIMIENTO, COMPLETE_PPE, resources)
        welding = self.engine.evaluate(Protocol.SOLDADURA, COMPLETE_PPE, resources)
        self.assertEqual(maintenance.state, AuthorizationState.AUTORIZADO)
        self.assertEqual(welding.state, AuthorizationState.RECURSOS_INCOMPLETOS)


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
        self.assertEqual(
            verifier.confirmations(),
            {"toolbox": True, "welding_helmet": False},
        )


class EventLoggerTests(unittest.TestCase):
    def test_authorized_logging_has_no_frame_duplicates(self):
        engine = AuthorizationEngine()
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "events.csv"
            logger = AuthorizationEventLogger(path)
            blocked = engine.evaluate(Protocol.MANTENIMIENTO, COMPLETE_PPE, NO_RESOURCES)
            authorized = engine.evaluate(
                Protocol.MANTENIMIENTO,
                COMPLETE_PPE,
                {"toolbox": True, "welding_helmet": False},
            )

            self.assertFalse(logger.observe(blocked, "MANUAL_MVP"))
            self.assertTrue(logger.observe(authorized, "MANUAL_MVP"))
            self.assertFalse(logger.observe(authorized, "MANUAL_MVP"))

            with path.open(newline="", encoding="utf-8") as handle:
                rows = list(csv.DictReader(handle))
            self.assertEqual(len(rows), 1)
            self.assertEqual(rows[0]["protocol"], "MANTENIMIENTO")
            self.assertEqual(rows[0]["state"], "AUTORIZADO")
            self.assertEqual(rows[0]["verification_mode"], "MANUAL_MVP")


class SoundFeedbackTests(unittest.TestCase):
    def test_sounds_only_on_face_and_authorization_edges(self):
        feedback = SoundFeedback()
        played = []
        feedback._play = played.append

        self.assertTrue(feedback.observe_face(True))
        self.assertFalse(feedback.observe_face(True))
        self.assertFalse(feedback.observe_face(False))
        self.assertFalse(feedback.observe_face(True))
        self.assertTrue(feedback.observe_authorized("MANTENIMIENTO", True))
        self.assertFalse(feedback.observe_authorized("MANTENIMIENTO", True))
        self.assertEqual(played, ["face", "authorized"])


if __name__ == "__main__":
    unittest.main()
