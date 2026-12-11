import unittest
from import_data import canonical_client

class ClientNormalizationTests(unittest.TestCase):
    def test_prefixed_and_unprefixed_names_match(self):
        self.assertEqual(canonical_client('CLIENT_NAME')[0], canonical_client('123 - CLIENT_NAME')[0])

    def test_whitespace_and_case_are_ignored(self):
        self.assertEqual(canonical_client('  Client   Name ')[0], canonical_client('CLIENT NAME')[0])

    def test_internal_hyphen_is_preserved(self):
        self.assertEqual(canonical_client('GUY-SAT')[1], 'GUY-SAT')

if __name__ == '__main__': unittest.main()
