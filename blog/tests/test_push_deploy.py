"""推送部署链路测试"""

import subprocess
import tempfile
from pathlib import Path
from unittest.mock import patch

from django.contrib.auth.models import User
from django.core.management import call_command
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
                        "_save_and_publish": "1",
                    },
                    follow=False,
                )

        # 应触发推送命令
        push_calls = [c for c in mock_call.call_args_list if c.args and c.args[0] == "push"]
        self.assertTrue(push_calls, "保存并发布应调用 push 命令")
