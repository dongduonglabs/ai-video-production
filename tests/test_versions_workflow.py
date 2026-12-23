"""Versions together with the four production workflows and frozen channel settings."""
from test_workflow import Workspace, ps, wm
import version_manager as vm


class WorkflowVersions(Workspace):
    def restore(self, number, scope, target=None):
        token = vm.plan_restore(self.folder, number, scope, target).token()
        return vm.restore(self.folder, number, scope, target, token)

    def test_switch_and_return(self):
        for name in ("guided", "standard", "streamlined", "detailed"):
            with self.subTest(name):
                self.plan()
                self.freeze(name)
                vm.create(self.folder, name, "full")
                number = vm.history(self.folder)[-1]["id"]
                other = "standard" if name != "standard" else "detailed"
                self.freeze(other)
                self.assertEqual(vm.history(self.folder)[-1]["trigger"], "workflow")
                self.doc("script", body="Lời khác")
                result = self.restore(number, "all")
                self.assertTrue(result["restored"])
                self.assertEqual(wm.episode(self.folder)["workflow"]["id"], other, "bản chốt chờ người dùng xác nhận")
                draft = wm.episode(self.folder, True)
                self.assertEqual(draft["workflow"]["id"], name)
                self.assertEqual(ps.report(self.folder)["blockers"], [])
                wm.snapshot(self.folder, wm.token(draft))
                self.assertEqual(ps.report(self.folder)["workflow"], name)

    def test_verified_input_is_checked_again(self):
        self.assertEqual(vm.weaker_inputs({"voice": {"path": "a.mp3", "status": "verified"}, "music": {"status": "missing"}}),
                         {"voice": {"path": "a.mp3", "status": "provided"}, "music": {"status": "missing"}})

    def test_fork_waits_for_a_new_decision(self):
        self.plan()
        self.freeze("detailed")
        vm.create(self.folder, kind="full")
        result = vm.fork(self.folder, vm.history(self.folder)[-1]["id"], "demo-hai")
        self.assertNotIn("warning", result)
        target = self.folder.parent / "demo-hai"
        self.assertIsNone(wm.episode(target))
        draft = wm.episode(target, True)
        self.assertEqual((draft["workflow"]["id"], draft["revision"], draft["slug"]), ("detailed", 1, "demo-hai"))
        self.assertEqual(ps.report(target)["blockers"], [])


if __name__ == "__main__":
    import unittest
    unittest.main()
