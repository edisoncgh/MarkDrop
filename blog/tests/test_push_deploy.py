"""推送部署链路测试"""

import subprocess
import tempfile
from pathlib import Path
from unittest.mock import patch

from django.contrib.auth.models import User
from django.core.management import call_command
from django.core.management.base import CommandError
from django.test import TestCase, override_settings

from blog.models import Post


class PushCommandTest(TestCase):
    """push 命令在本地 git 仓库上的提交行为"""

    def _init_git_repo(self, path):
        subprocess.run(["git", "init"], cwd=path, check=True, capture_output=True)
        subprocess.run(
            ["git", "-c", "user.email=t@t.c", "-c", "user.name=t", "commit", "--allow-empty", "-m", "init"],
            cwd=path, check=True, capture_output=True,
        )

    def test_push_commits_changes_without_remote(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            repo = Path(tmpdir)
            self._init_git_repo(repo)
            (repo / "new-file.html").write_text("hello")

            with override_settings(OUTPUT_DIR=tmpdir):
                call_command("push", "--no-push")

            log = subprocess.run(
                ["git", "log", "--format=%s", "-1"],
                cwd=repo, capture_output=True, text=True,
            ).stdout.strip()
            self.assertEqual(log, "Update blog content")

            # 工作区应干净
            status = subprocess.run(
                ["git", "status", "--porcelain"],
                cwd=repo, capture_output=True, text=True,
            ).stdout.strip()
            self.assertEqual(status, "")

    def test_push_with_no_changes_is_noop(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            repo = Path(tmpdir)
            self._init_git_repo(repo)

            # 不应报错也不应产生新提交
            with override_settings(OUTPUT_DIR=tmpdir):
                call_command("push", "--no-push")

            count = subprocess.run(
                ["git", "rev-list", "--count", "HEAD"],
                cwd=repo, capture_output=True, text=True,
            ).stdout.strip()
            self.assertEqual(count, "1")

    def test_push_pushes_existing_unpushed_commit_when_worktree_clean(self):
        """工作区干净但本地提交领先远端时，仍应执行 push"""
        with tempfile.TemporaryDirectory() as tmpdir:
            root = Path(tmpdir)
            repo = root / "repo"
            remote = root / "remote.git"
            repo.mkdir()

            subprocess.run(["git", "init", "--bare", str(remote)], check=True, capture_output=True)
            self._init_git_repo(repo)
            branch = subprocess.run(
                ["git", "branch", "--show-current"],
                cwd=repo, capture_output=True, text=True, check=True,
            ).stdout.strip()
            subprocess.run(
                ["git", "remote", "add", "origin", str(remote)],
                cwd=repo, check=True, capture_output=True,
            )
            subprocess.run(
                ["git", "push", "-u", "origin", branch],
                cwd=repo, check=True, capture_output=True,
            )

            subprocess.run(
                ["git", "-c", "user.email=t@t.c", "-c", "user.name=t", "commit", "--allow-empty", "-m", "unpushed"],
                cwd=repo, check=True, capture_output=True,
            )

            with override_settings(OUTPUT_DIR=str(repo)):
                call_command("push")

            local_head = subprocess.run(
                ["git", "rev-parse", "HEAD"],
                cwd=repo, capture_output=True, text=True, check=True,
            ).stdout.strip()
            remote_head = subprocess.run(
                ["git", "--git-dir", str(remote), "rev-parse", branch],
                capture_output=True, text=True, check=True,
            ).stdout.strip()
            self.assertEqual(local_head, remote_head)

    def test_push_failure_raises_command_error(self):
        """推送失败不能让调用方误以为发布成功"""
        with tempfile.TemporaryDirectory() as tmpdir:
            repo = Path(tmpdir)
            self._init_git_repo(repo)
            (repo / "new-file.html").write_text("hello")

            with override_settings(OUTPUT_DIR=tmpdir):
                with self.assertRaises(CommandError):
                    call_command("push")

    @patch("blog.management.commands.push.subprocess.run")
    def test_push_timeout_raises_command_error_instead_of_hanging(self, mock_run):
        """git 网络 stall 时应按失败处理，不能让 Admin 请求一直挂起"""
        with tempfile.TemporaryDirectory() as tmpdir:
            repo = Path(tmpdir)
            (repo / ".git").mkdir()

            def fake_run(cmd, **kwargs):
                if cmd[1] == "status":
                    return subprocess.CompletedProcess(cmd, 0, stdout=" M index.html\n", stderr="")
                if cmd[1] in {"add", "commit"}:
                    return subprocess.CompletedProcess(cmd, 0, stdout="", stderr="")
                if cmd[1] == "rev-list":
                    return subprocess.CompletedProcess(cmd, 0, stdout="0\n", stderr="")
                if "push" in cmd:
                    raise subprocess.TimeoutExpired(cmd, 30)
                return subprocess.CompletedProcess(cmd, 0, stdout="", stderr="")

            mock_run.side_effect = fake_run

            with override_settings(OUTPUT_DIR=tmpdir):
                with self.assertRaises(CommandError):
                    call_command("push")

            push_attempts = sum(
                1 for call in mock_run.call_args_list if "push" in call.args[0]
            )
            self.assertEqual(push_attempts, 3)


class AdminPublishWiringTest(TestCase):
    """Admin 保存并发布按钮应串联 生成 + 推送"""

    def setUp(self):
        self.user = User.objects.create_superuser("admin", "a@b.c", "pw")

    def test_save_and_publish_calls_push(self):
        self.client.force_login(self.user)
        post = Post.objects.create(
            title="测试", content="正文", status="published"
        )

        with patch("blog.admin.call_command") as mock_call:
            with patch("blog.admin.StaticSiteGenerator") as mock_gen:
                resp = self.client.post(
                    f"/admin/blog/post/{post.pk}/change/",
                    {
                        "title": "测试",
                        "content": "正文",
                        "status": "published",
                        "blog_post_save_and_publish_static": "1",
                    },
                    follow=False,
                )

        # 应触发推送命令
        push_calls = [c for c in mock_call.call_args_list if c.args and c.args[0] == "push"]
        self.assertTrue(push_calls, "保存并发布应调用 push 命令")
