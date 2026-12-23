import unittest

from build import MAX_OLDER, older_versions


def entry(version, **more):
    return {"id": "a", "name": "A", "version": version, "download": f"u/a-{version}.lwp", "sha256": version, "size": 1, "format": 1, **more}


class OlderVersionsTest(unittest.TestCase):
    def test_a_new_version_keeps_the_ones_before_it(self):
        self.assertEqual(older_versions(entry("1.0"), None), [])
        first = {"version": "1.0", "download": "u/a-1.0.lwp", "sha256": "1.0", "size": 1, "format": 1}
        self.assertEqual(older_versions(entry("1.1"), entry("1.0")), [first])
        # Packed again without a new version: its history stays, and it is not in it.
        self.assertEqual(older_versions(entry("1.1"), entry("1.1", versions=[first])), [first])

    def test_only_the_last_few_stay(self):
        old = [{"version": f"1.{n}"} for n in range(9, 0, -1)]
        found = older_versions(entry("3.0"), entry("2.0", versions=old))
        self.assertEqual([v["version"] for v in found], ["2.0", "1.9", "1.8", "1.7", "1.6"])
        self.assertEqual(len(found), MAX_OLDER)


if __name__ == "__main__":
    unittest.main()
