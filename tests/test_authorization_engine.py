import unittest

from sihoe.models.states import AuthorizationState
from sihoe.rules.authorization_engine import AuthorizationEngine
from sihoe.vision.ppe_detector import Detection


def detection(label: str) -> Detection:
    return Detection(label=label, confidence=0.9, box=(0, 0, 10, 10))


class AuthorizationEngineTests(unittest.TestCase):
    def setUp(self):
        self.engine = AuthorizationEngine({"person", "helmet", "boots"})

    def test_requires_a_person_first(self):
        result = self.engine.evaluate_ppe([detection("helmet")])
        self.assertEqual(result.state, AuthorizationState.NO_IDENTIFICADO)

    def test_lists_missing_ppe(self):
        result = self.engine.evaluate_ppe([detection("person")])
        self.assertEqual(result.state, AuthorizationState.EPP_INCOMPLETO)
        self.assertEqual(result.missing, ("casco", "calzado"))

    def test_approves_complete_ppe(self):
        items = [detection("person"), detection("helmet"), detection("boots")]
        result = self.engine.evaluate_ppe(items)
        self.assertEqual(result.state, AuthorizationState.EPP_APROBADO)

    def test_marks_unsupported_boot_detection_as_not_available(self):
        engine = AuthorizationEngine({"person", "helmet"})
        result = engine.evaluate_ppe([detection("person"), detection("helmet")])
        self.assertIsNone(result.boots)
        self.assertEqual(result.state, AuthorizationState.EPP_APROBADO)


if __name__ == "__main__":
    unittest.main()
