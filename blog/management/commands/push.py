"""
推送静态站点到 GitHub Pages
用法: python manage.py push
"""

import os
import subprocess
from pathlib import Path

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError


class Command(BaseCommand):
    help = "推送静态站点到 GitHub Pages"

    def add_arguments(self, parser):
        parser.add_argument(
            "--message",
            "-m",
            default="Update blog content",
            help="提交消息",
        )
        parser.add_argument(
            "--no-push",
            action="store_true",
            help="只提交，不推送",
        )

    def _run_git(self, args, cwd):
        """运行 git 命令，失败时抛出带 stderr 的 CommandError"""
        result = subprocess.run(
            ["git", *args],
            cwd=cwd,
            capture_output=True,
            text=True,
        )
        if result.returncode != 0:
            detail = (result.stderr or result.stdout).strip()
            raise CommandError(f"git {' '.join(args)} 失败: {detail}")
        return result

    def _ahead_count(self, cwd):
        """本地 HEAD 领先上游的提交数；没有上游时返回 0"""
        result = subprocess.run(
            ["git", "rev-list", "--count", "@{u}..HEAD"],
            cwd=cwd,
            capture_output=True,
            text=True,
        )
        if result.returncode != 0:
            return 0
        try:
            return int(result.stdout.strip() or "0")
        except ValueError:
            return 0

    def handle(self, *args, **options):
        output_dir = Path(settings.OUTPUT_DIR)

        if not (output_dir / ".git").exists():
            raise CommandError(
                "output 目录不是 git 仓库，请先运行: python manage.py init_output"
            )

        status = self._run_git(["status", "--porcelain"], cwd=output_dir)
        has_changes = bool(status.stdout.strip())
        committed = False

        if has_changes:
            self.stdout.write("📦 添加变更...")
            self._run_git(["add", "."], cwd=output_dir)

            message = options["message"]
            self.stdout.write(f"💾 提交: {message}")
            self._run_git(["commit", "-m", message], cwd=output_dir)
            committed = True

        ahead = self._ahead_count(output_dir)

        if options["no_push"]:
            if committed:
                self.stdout.write(self.style.SUCCESS("✅ 已提交，未推送"))
            elif ahead:
                self.stdout.write(self.style.WARNING(f"本地已有 {ahead} 个提交未推送"))
            else:
                self.stdout.write(self.style.WARNING("没有变更需要提交"))
            return

        if not committed and ahead == 0:
            self.stdout.write(self.style.WARNING("没有变更需要提交"))
            return

        if not committed and ahead > 0:
            self.stdout.write(f"检测到 {ahead} 个本地提交尚未推送")

        env = os.environ.copy()
        env["GIT_TERMINAL_PROMPT"] = "0"
        last_error = ""

        for attempt in range(3):
            self.stdout.write(f"🚀 推送中... (尝试 {attempt + 1}/3)")
            try:
                result = subprocess.run(
                    ["git", "-c", "http.version=HTTP/1.1", "push"],
                    cwd=output_dir,
                    capture_output=True,
                    text=True,
                    env=env,
                    timeout=30,
                )
            except subprocess.TimeoutExpired:
                last_error = "git push 超过 30 秒无响应"
            else:
                if result.returncode == 0:
                    self.stdout.write(self.style.SUCCESS("✅ 推送成功！"))
                    return
                last_error = (result.stderr or result.stdout).strip()

            if attempt < 2:
                self.stdout.write(self.style.WARNING("推送失败，正在重试..."))

        raise CommandError(f"推送失败: {last_error}")
