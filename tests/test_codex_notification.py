import json
import os
from pathlib import Path
import subprocess
import tempfile
import threading
import unittest
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer


ROOT = Path(__file__).resolve().parents[1]
CONTENT_SCRIPT = ROOT / "dot_local" / "bin" / "executable_codex-notification-content"
LOCAL_NOTIFY_SCRIPT = ROOT / "dot_local" / "bin" / "executable_local-notify"
NOTIFY_VOICE_SCRIPT = ROOT / "dot_local" / "bin" / "executable_notify-voice"
CODEX_NOTIFY_SCRIPT = ROOT / "dot_local" / "bin" / "executable_codex-notify"
AGENT_NOTIFY_SCRIPT = ROOT / "dot_local" / "bin" / "executable_agent-notify"
REMOTE_NOTIFY_SCRIPT = ROOT / "dot_local" / "bin" / "executable_remote-notify"
CODEX_CONFIG_MODIFIER = ROOT / "dot_codex" / "modify_private_config.toml.tmpl"


class ChatCompletionServer:
    def __init__(self, content, status=200):
        self.requests = []
        requests = self.requests
        response_body = json.dumps(
            {"choices": [{"message": {"content": json.dumps(content, ensure_ascii=False)}}]},
            ensure_ascii=False,
        ).encode("utf-8")

        class Handler(BaseHTTPRequestHandler):
            def do_POST(self):
                length = int(self.headers.get("Content-Length", "0"))
                requests.append(
                    {
                        "path": self.path,
                        "body": json.loads(self.rfile.read(length).decode("utf-8")),
                    }
                )
                self.send_response(status)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(response_body)))
                self.end_headers()
                self.wfile.write(response_body)

            def log_message(self, _format, *_args):
                return

        self.server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)

    @property
    def base_url(self):
        host, port = self.server.server_address
        return f"http://{host}:{port}"

    def __enter__(self):
        self.thread.start()
        return self

    def __exit__(self, exc_type, exc, traceback):
        self.server.shutdown()
        self.server.server_close()
        self.thread.join()


class TextToSpeechServer:
    def __init__(self):
        self.requests = []
        requests = self.requests
        response_body = b"RIFF....WAVEfmt "

        class Handler(BaseHTTPRequestHandler):
            def do_POST(self):
                length = int(self.headers.get("Content-Length", "0"))
                requests.append(json.loads(self.rfile.read(length).decode("utf-8")))
                self.send_response(200)
                self.send_header("Content-Type", "audio/wav")
                self.send_header("Content-Length", str(len(response_body)))
                self.end_headers()
                self.wfile.write(response_body)

            def log_message(self, _format, *_args):
                return

        self.server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)

    @property
    def url(self):
        host, port = self.server.server_address
        return f"http://{host}:{port}/tts"

    def __enter__(self):
        self.thread.start()
        return self

    def __exit__(self, exc_type, exc, traceback):
        self.server.shutdown()
        self.server.server_close()
        self.thread.join()


class CodexNotificationContentIntegrationTest(unittest.TestCase):
    def test_complete_turn_becomes_a_ready_to_deliver_notification(self):
        model_output = {
            "status": "completed",
            "action_required": False,
            "display_message": "已优化通知提示词，相关测试已通过",
            "action_text": "",
            "spoken_message": "通知文の調整は終わったわよ。テストもちゃんと通ってる。",
        }
        turn_evidence = {
            "source": "Codex",
            "project": "my-dotfiles",
            "user_message": "优化 Codex 的通知提示词",
            "assistant_message": "已优化通知提示词，并运行相关测试，全部通过。",
        }

        with tempfile.TemporaryDirectory() as tmp, ChatCompletionServer(model_output) as server:
            env = os.environ.copy()
            env.update(
                {
                    "XDG_CACHE_HOME": tmp,
                    "NOTIFY_VOICE_OPENAI_BASE_URL": server.base_url,
                    "NOTIFY_VOICE_OPENAI_MODEL": "test-model",
                }
            )
            result = subprocess.run(
                [str(CONTENT_SCRIPT)],
                input=json.dumps(turn_evidence, ensure_ascii=False),
                capture_output=True,
                text=True,
                env=env,
                check=False,
            )

        self.assertEqual(result.returncode, 0)
        self.assertEqual(result.stderr, "")
        self.assertEqual(
            json.loads(result.stdout),
            {
                "summary": "Codex · my-dotfiles · 已完成",
                "body": "已优化通知提示词，相关测试已通过",
                "spoken_message": "通知文の調整は終わったわよ。テストもちゃんと通ってる。",
                "generation_status": "ai",
            },
        )
        request_body = server.requests[0]["body"]
        self.assertEqual(server.requests[0]["path"], "/v1/chat/completions")
        self.assertEqual(request_body["model"], "test-model")
        self.assertEqual(request_body["messages"][0]["role"], "system")
        self.assertEqual(request_body["messages"][-1]["role"], "user")
        self.assertEqual(
            json.loads(request_body["messages"][-1]["content"]),
            turn_evidence,
        )

    def test_project_metadata_cannot_break_the_fixed_title_structure(self):
        model_output = {
            "status": "completed",
            "action_required": False,
            "display_message": "已完成",
            "action_text": "",
            "spoken_message": "終わったわよ。",
        }
        turn_evidence = {
            "source": "Codex",
            "project": "alpha\n· beta",
            "user_message": "处理任务",
            "assistant_message": "任务已完成。",
        }

        with tempfile.TemporaryDirectory() as tmp, ChatCompletionServer(model_output) as server:
            env = os.environ.copy()
            env.update(
                {
                    "XDG_CACHE_HOME": tmp,
                    "NOTIFY_VOICE_OPENAI_BASE_URL": server.base_url,
                    "NOTIFY_VOICE_OPENAI_MODEL": "test-model",
                }
            )
            result = subprocess.run(
                [str(CONTENT_SCRIPT)],
                input=json.dumps(turn_evidence, ensure_ascii=False),
                capture_output=True,
                text=True,
                env=env,
                check=False,
            )

        self.assertEqual(result.returncode, 0)
        self.assertEqual(
            json.loads(result.stdout)["summary"],
            "Codex · alpha - beta · 已完成",
        )

    def test_complete_turn_evidence_is_sent_to_the_model_without_truncation(self):
        model_output = {
            "status": "completed",
            "action_required": False,
            "display_message": "已处理完整输入",
            "action_text": "",
            "spoken_message": "入力全体を処理したわよ。",
        }
        turn_evidence = {
            "source": "Codex",
            "project": "my-dotfiles",
            "user_message": "用户消息开头\n" + ("甲" * 6000) + "\n用户消息结尾",
            "assistant_message": "助手回答开头\n" + ("乙" * 9000) + "\n助手回答结尾",
        }

        with tempfile.TemporaryDirectory() as tmp, ChatCompletionServer(model_output) as server:
            env = os.environ.copy()
            env.update(
                {
                    "XDG_CACHE_HOME": tmp,
                    "NOTIFY_VOICE_OPENAI_BASE_URL": server.base_url,
                    "NOTIFY_VOICE_OPENAI_MODEL": "test-model",
                }
            )
            result = subprocess.run(
                [str(CONTENT_SCRIPT)],
                input=json.dumps(turn_evidence, ensure_ascii=False),
                capture_output=True,
                text=True,
                env=env,
                check=False,
            )

        self.assertEqual(result.returncode, 0)
        sent_evidence = json.loads(server.requests[0]["body"]["messages"][-1]["content"])
        self.assertEqual(sent_evidence, turn_evidence)

    def test_invalid_model_result_becomes_a_deterministic_fallback(self):
        model_output = {
            "status": "celebrating",
            "action_required": False,
            "display_message": "随便写点什么",
            "action_text": "",
            "spoken_message": "適当な通知よ。",
        }
        turn_evidence = {
            "source": "Codex",
            "project": "my-dotfiles",
            "user_message": "检查通知配置",
            "assistant_message": "\n\n现有信息不足，暂时无法确认配置是否正确。\n请查看详细输出。",
        }

        with tempfile.TemporaryDirectory() as tmp, ChatCompletionServer(model_output) as server:
            env = os.environ.copy()
            env.update(
                {
                    "XDG_CACHE_HOME": tmp,
                    "NOTIFY_VOICE_OPENAI_BASE_URL": server.base_url,
                    "NOTIFY_VOICE_OPENAI_MODEL": "test-model",
                }
            )
            result = subprocess.run(
                [str(CONTENT_SCRIPT)],
                input=json.dumps(turn_evidence, ensure_ascii=False),
                capture_output=True,
                text=True,
                env=env,
                check=False,
            )

        self.assertEqual(result.returncode, 0)
        self.assertEqual(result.stderr, "")
        self.assertEqual(
            json.loads(result.stdout),
            {
                "summary": "Codex · my-dotfiles · 结果待确认",
                "body": "现有信息不足，暂时无法确认配置是否正确。",
                "spoken_message": "Codexから結果が届いたわ。内容を確認して。",
                "generation_status": "fallback",
            },
        )

    def test_valid_result_is_reused_without_a_second_model_request(self):
        model_output = {
            "status": "completed",
            "action_required": False,
            "display_message": "已完成通知调整",
            "action_text": "",
            "spoken_message": "通知の調整は終わったわよ。",
        }
        turn_evidence = {
            "source": "Codex",
            "project": "my-dotfiles",
            "user_message": "调整通知",
            "assistant_message": "通知调整已经完成。",
        }

        with tempfile.TemporaryDirectory() as tmp, ChatCompletionServer(model_output) as server:
            env = os.environ.copy()
            env.update(
                {
                    "XDG_CACHE_HOME": tmp,
                    "NOTIFY_VOICE_OPENAI_BASE_URL": server.base_url,
                    "NOTIFY_VOICE_OPENAI_MODEL": "test-model",
                }
            )
            results = [
                subprocess.run(
                    [str(CONTENT_SCRIPT)],
                    input=json.dumps(turn_evidence, ensure_ascii=False),
                    capture_output=True,
                    text=True,
                    env=env,
                    check=False,
                )
                for _ in range(2)
            ]

        self.assertTrue(all(result.returncode == 0 for result in results))
        self.assertEqual(results[0].stdout, results[1].stdout)
        self.assertEqual(len(server.requests), 1)

    def test_generated_messages_are_normalized_and_limited_before_delivery(self):
        model_output = {
            "status": "completed",
            "action_required": True,
            "display_message": (
                "**已完成通知提示词调整并通过全部测试。**\n"
                + "这是一段不应出现在桌面通知中的冗长补充说明" * 5
            ),
            "action_text": "运行 `chezmoi apply`。" + "然后执行其他不相关操作" * 5,
            "spoken_message": (
                "通知文の調整は終わったわよ。"
                "テストもちゃんと通ってる。"
                "これは不要な三文目よ。"
            ),
        }
        turn_evidence = {
            "source": "Codex",
            "project": "my-dotfiles",
            "user_message": "调整通知",
            "assistant_message": "通知提示词已调整，测试通过；需要运行 chezmoi apply。",
        }

        with tempfile.TemporaryDirectory() as tmp, ChatCompletionServer(model_output) as server:
            env = os.environ.copy()
            env.update(
                {
                    "XDG_CACHE_HOME": tmp,
                    "NOTIFY_VOICE_OPENAI_BASE_URL": server.base_url,
                    "NOTIFY_VOICE_OPENAI_MODEL": "test-model",
                }
            )
            result = subprocess.run(
                [str(CONTENT_SCRIPT)],
                input=json.dumps(turn_evidence, ensure_ascii=False),
                capture_output=True,
                text=True,
                env=env,
                check=False,
            )

        self.assertEqual(result.returncode, 0)
        self.assertEqual(
            json.loads(result.stdout),
            {
                "summary": "Codex · my-dotfiles · 已完成 · 需要操作",
                "body": "已完成通知提示词调整并通过全部测试。\n下一步：运行 chezmoi apply。",
                "spoken_message": "通知文の調整は終わったわよ。テストもちゃんと通ってる。",
                "generation_status": "ai",
            },
        )

    def test_validation_failure_log_does_not_record_turn_evidence_or_spoken_text(self):
        model_output = {
            "status": "not-a-status",
            "action_required": False,
            "display_message": "不应采用的摘要",
            "action_text": "",
            "spoken_message": "ログに残してはいけない音声。",
        }
        turn_evidence = {
            "source": "Codex",
            "project": "private-project",
            "user_message": "secret-user-request",
            "assistant_message": "secret-assistant-result",
        }

        with tempfile.TemporaryDirectory() as tmp, ChatCompletionServer(model_output) as server:
            env = os.environ.copy()
            env.update(
                {
                    "XDG_CACHE_HOME": tmp,
                    "NOTIFY_VOICE_OPENAI_BASE_URL": server.base_url,
                    "NOTIFY_VOICE_OPENAI_MODEL": "test-model",
                }
            )
            result = subprocess.run(
                [str(CONTENT_SCRIPT)],
                input=json.dumps(turn_evidence, ensure_ascii=False),
                capture_output=True,
                text=True,
                env=env,
                check=False,
            )
            debug_log = Path(tmp) / "codex-notification" / "debug.log"
            log_text = debug_log.read_text(encoding="utf-8")

        self.assertEqual(result.returncode, 0)
        self.assertIn("validation_failed", log_text)
        self.assertNotIn("secret-user-request", log_text)
        self.assertNotIn("secret-assistant-result", log_text)
        self.assertNotIn("ログに残してはいけない音声", log_text)

    def test_oversized_request_is_identified_without_a_second_model_call(self):
        turn_evidence = {
            "source": "Codex",
            "project": "my-dotfiles",
            "user_message": "甲" * 1000,
            "assistant_message": "乙" * 1000,
        }

        with tempfile.TemporaryDirectory() as tmp, ChatCompletionServer({}, status=413) as server:
            env = os.environ.copy()
            env.update(
                {
                    "XDG_CACHE_HOME": tmp,
                    "NOTIFY_VOICE_OPENAI_BASE_URL": server.base_url,
                    "NOTIFY_VOICE_OPENAI_MODEL": "test-model",
                }
            )
            result = subprocess.run(
                [str(CONTENT_SCRIPT)],
                input=json.dumps(turn_evidence, ensure_ascii=False),
                capture_output=True,
                text=True,
                env=env,
                check=False,
            )
            debug_log = Path(tmp) / "codex-notification" / "debug.log"
            log_text = debug_log.read_text(encoding="utf-8")

        self.assertEqual(result.returncode, 0)
        self.assertEqual(json.loads(result.stdout)["generation_status"], "fallback")
        self.assertEqual(len(server.requests), 1)
        self.assertIn("input_too_large", log_text)


class CodexLocalDeliveryIntegrationTest(unittest.TestCase):
    def write_stub(self, path, content):
        path.write_text(content, encoding="utf-8")
        path.chmod(0o755)

    def test_display_is_sent_before_the_pre_generated_spoken_message(self):
        turn_evidence = {
            "source": "Codex",
            "project": "my-dotfiles",
            "user_message": "raw-private-request",
            "assistant_message": "raw-private-result",
        }
        ready_notification = {
            "summary": "Codex · my-dotfiles · 已完成",
            "body": "已更新通知",
            "spoken_message": "通知の更新は終わったわよ。",
            "generation_status": "ai",
        }

        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            bin_dir = tmp_path / "bin"
            bin_dir.mkdir()
            event_log = tmp_path / "events.log"
            evidence_log = tmp_path / "evidence.json"

            self.write_stub(
                bin_dir / "codex-notification-content",
                "#!/bin/sh\n"
                "tee \"$TEST_EVIDENCE_LOG\" >/dev/null\n"
                f"printf '%s\\n' '{json.dumps(ready_notification, ensure_ascii=False)}'\n",
            )
            self.write_stub(
                bin_dir / "notify-send",
                "#!/bin/sh\n"
                "printf 'display\\n' >> \"$TEST_EVENT_LOG\"\n"
                "printf '%s\\n' \"$@\" >> \"$TEST_EVENT_LOG\"\n",
            )
            self.write_stub(
                bin_dir / "notify-voice",
                "#!/bin/sh\n"
                "printf 'voice\\n' >> \"$TEST_EVENT_LOG\"\n"
                "printf '%s\\n' \"$@\" >> \"$TEST_EVENT_LOG\"\n",
            )
            self.write_stub(bin_dir / "grep", "#!/bin/sh\nexit 1\n")

            env = os.environ.copy()
            env.update(
                {
                    "PATH": f"{bin_dir}:/usr/bin:/bin",
                    "NOTIFY_VOICE_ENABLED": "1",
                    "NOTIFY_VOICE_TIMEOUT": "1",
                    "TEST_EVENT_LOG": str(event_log),
                    "TEST_EVIDENCE_LOG": str(evidence_log),
                    "XDG_CACHE_HOME": str(tmp_path / "cache"),
                    "XDG_RUNTIME_DIR": str(tmp_path / "runtime"),
                    "DBUS_SESSION_BUS_ADDRESS": "unix:path=/tmp/test-bus",
                }
            )
            result = subprocess.run(
                [str(LOCAL_NOTIFY_SCRIPT), "--codex-input"],
                input=json.dumps(turn_evidence, ensure_ascii=False),
                capture_output=True,
                text=True,
                env=env,
                check=False,
            )

            delivered_evidence = json.loads(evidence_log.read_text(encoding="utf-8"))
            events = event_log.read_text(encoding="utf-8").splitlines()
            notification_log = (
                tmp_path / "cache" / "agent-notify" / "notifications.log"
            ).read_text(encoding="utf-8")

        self.assertEqual(result.returncode, 0)
        self.assertEqual(result.stderr, "")
        self.assertEqual(delivered_evidence, turn_evidence)
        self.assertEqual(
            events,
            [
                "display",
                "-a",
                "Codex",
                "Codex · my-dotfiles · 已完成",
                "已更新通知",
                "voice",
                "--text",
                "通知の更新は終わったわよ。",
            ],
        )
        self.assertIn('app="Codex"', notification_log)
        self.assertIn('generation="ai"', notification_log)
        self.assertIn('summary="Codex · my-dotfiles · 已完成"', notification_log)
        self.assertIn('message="已更新通知"', notification_log)
        self.assertNotIn("raw-private-request", notification_log)
        self.assertNotIn("raw-private-result", notification_log)
        self.assertNotIn("通知の更新は終わったわよ", notification_log)


class PreGeneratedVoiceIntegrationTest(unittest.TestCase):
    def test_text_mode_synthesizes_the_given_message_without_polishing_it(self):
        spoken_message = "通知の更新は終わったわよ。"

        with tempfile.TemporaryDirectory() as tmp, TextToSpeechServer() as server:
            tmp_path = Path(tmp)
            bin_dir = tmp_path / "bin"
            bin_dir.mkdir()
            player_log = tmp_path / "player.log"
            player = bin_dir / "mpv"
            player.write_text(
                "#!/bin/sh\nprintf '%s\\n' \"$@\" > \"$TEST_PLAYER_LOG\"\n",
                encoding="utf-8",
            )
            player.chmod(0o755)

            env = os.environ.copy()
            env.update(
                {
                    "PATH": f"{bin_dir}:/usr/bin:/bin",
                    "XDG_CACHE_HOME": str(tmp_path / "cache"),
                    "NOTIFY_VOICE_TTS_URL": server.url,
                    "NOTIFY_VOICE_OPENAI_BASE_URL": "http://127.0.0.1:1",
                    "TEST_PLAYER_LOG": str(player_log),
                }
            )
            result = subprocess.run(
                [str(NOTIFY_VOICE_SCRIPT), "--text", spoken_message],
                capture_output=True,
                text=True,
                env=env,
                check=False,
            )
            player_args = player_log.read_text(encoding="utf-8").splitlines()

        self.assertEqual(result.returncode, 0)
        self.assertEqual(result.stderr, "")
        self.assertEqual(
            server.requests,
            [{"text": spoken_message, "lang": "Japanese", "translate": False}],
        )
        self.assertEqual(player_args[:2], ["--no-terminal", "--really-quiet"])


class CodexNotificationRoutingIntegrationTest(unittest.TestCase):
    def test_codex_payload_is_filtered_into_complete_turn_evidence_on_stdin(self):
        payload = {
            "type": "agent-turn-complete",
            "thread-id": "private-thread-id",
            "turn-id": "private-turn-id",
            "cwd": "/home/yydcnjjw/.local/share/chezmoi",
            "client": "codex-tui",
            "input-messages": [
                "早先的请求",
                "保留换行的最终请求\n第二行",
            ],
            "last-assistant-message": "完整的最终回答\n以及下一步",
        }

        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            bin_dir = tmp_path / "bin"
            bin_dir.mkdir()
            args_log = tmp_path / "args.log"
            stdin_log = tmp_path / "stdin.json"
            agent_notify = bin_dir / "agent-notify"
            agent_notify.write_text(
                "#!/bin/sh\n"
                "printf '%s\\n' \"$@\" > \"$TEST_ARGS_LOG\"\n"
                "tee \"$TEST_STDIN_LOG\" >/dev/null\n",
                encoding="utf-8",
            )
            agent_notify.chmod(0o755)

            env = os.environ.copy()
            env.update(
                {
                    "PATH": f"{bin_dir}:/usr/bin:/bin",
                    "TEST_ARGS_LOG": str(args_log),
                    "TEST_STDIN_LOG": str(stdin_log),
                }
            )
            result = subprocess.run(
                [str(CODEX_NOTIFY_SCRIPT), json.dumps(payload, ensure_ascii=False)],
                capture_output=True,
                text=True,
                env=env,
                check=False,
            )
            routed_evidence = json.loads(stdin_log.read_text(encoding="utf-8"))
            routed_args = args_log.read_text(encoding="utf-8").splitlines()

        self.assertEqual(result.returncode, 0)
        self.assertEqual(result.stderr, "")
        self.assertEqual(routed_args, ["--codex-input"])
        self.assertEqual(
            routed_evidence,
            {
                "source": "Codex",
                "project": "chezmoi",
                "user_message": "保留换行的最终请求\n第二行",
                "assistant_message": "完整的最终回答\n以及下一步",
            },
        )

    def test_agent_router_forwards_codex_input_to_the_local_notifier_over_stdin(self):
        turn_evidence = {
            "source": "Codex",
            "project": "chezmoi",
            "user_message": "完整请求",
            "assistant_message": "完整回答",
        }

        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            bin_dir = tmp_path / "bin"
            bin_dir.mkdir()
            args_log = tmp_path / "args.log"
            stdin_log = tmp_path / "stdin.json"
            local_notify = bin_dir / "local-notify"
            local_notify.write_text(
                "#!/bin/sh\n"
                "printf '%s\\n' \"$@\" > \"$TEST_ARGS_LOG\"\n"
                "tee \"$TEST_STDIN_LOG\" >/dev/null\n"
                "mkdir -p \"$XDG_CACHE_HOME/agent-notify\"\n"
                "printf 'final-delivery-record\\n' >> \"$XDG_CACHE_HOME/agent-notify/notifications.log\"\n",
                encoding="utf-8",
            )
            local_notify.chmod(0o755)

            env = os.environ.copy()
            env.update(
                {
                    "PATH": f"{bin_dir}:/usr/bin:/bin",
                    "TEST_ARGS_LOG": str(args_log),
                    "TEST_STDIN_LOG": str(stdin_log),
                    "XDG_CACHE_HOME": str(tmp_path / "cache"),
                }
            )
            result = subprocess.run(
                [str(AGENT_NOTIFY_SCRIPT), "--codex-input"],
                input=json.dumps(turn_evidence, ensure_ascii=False),
                capture_output=True,
                text=True,
                env=env,
                check=False,
            )
            routed_evidence = json.loads(stdin_log.read_text(encoding="utf-8"))
            routed_args = args_log.read_text(encoding="utf-8").splitlines()
            notification_log = (
                tmp_path / "cache" / "agent-notify" / "notifications.log"
            ).read_text(encoding="utf-8").splitlines()

        self.assertEqual(result.returncode, 0)
        self.assertEqual(result.stderr, "")
        self.assertEqual(routed_args, ["--codex-input"])
        self.assertEqual(routed_evidence, turn_evidence)
        self.assertEqual(notification_log, ["final-delivery-record"])

    def test_remote_router_keeps_turn_evidence_out_of_the_ssh_command_line(self):
        turn_evidence = {
            "source": "Codex",
            "project": "chezmoi",
            "user_message": "private user request",
            "assistant_message": "private assistant result",
        }

        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            bin_dir = tmp_path / "bin"
            bin_dir.mkdir()
            args_log = tmp_path / "args.log"
            stdin_log = tmp_path / "stdin.json"
            ssh = bin_dir / "ssh"
            ssh.write_text(
                "#!/bin/sh\n"
                "printf '%s\\n' \"$@\" > \"$TEST_ARGS_LOG\"\n"
                "tee \"$TEST_STDIN_LOG\" >/dev/null\n",
                encoding="utf-8",
            )
            ssh.chmod(0o755)

            env = os.environ.copy()
            env.update(
                {
                    "PATH": f"{bin_dir}:/usr/bin:/bin",
                    "TEST_ARGS_LOG": str(args_log),
                    "TEST_STDIN_LOG": str(stdin_log),
                }
            )
            result = subprocess.run(
                [str(REMOTE_NOTIFY_SCRIPT), "--host", "desktop-host", "--codex-input"],
                input=json.dumps(turn_evidence, ensure_ascii=False),
                capture_output=True,
                text=True,
                env=env,
                check=False,
            )
            routed_evidence = json.loads(stdin_log.read_text(encoding="utf-8"))
            ssh_args = args_log.read_text(encoding="utf-8").splitlines()

        self.assertEqual(result.returncode, 0)
        self.assertEqual(result.stderr, "")
        self.assertEqual(routed_evidence, turn_evidence)
        self.assertEqual(
            ssh_args,
            [
                "--",
                "desktop-host",
                (
                    'PATH="$HOME/.local/bin:$PATH"; export PATH; exec local-notify '
                    "'--codex-input' '--notification-route' 'remote'"
                ),
            ],
        )
        self.assertNotIn("private user request", " ".join(ssh_args))
        self.assertNotIn("private assistant result", " ".join(ssh_args))


class CodexNotificationConfigIntegrationTest(unittest.TestCase):
    def test_modifier_adds_notify_without_taking_ownership_of_other_settings(self):
        existing_config = (
            'model = "gpt-5.6-sol"\n'
            'model_reasoning_effort = "xhigh"\n'
            "\n"
            '[plugins."sites@openai-bundled"]\n'
            "enabled = true\n"
        )
        template = CODEX_CONFIG_MODIFIER.read_text(encoding="utf-8")
        rendered = subprocess.run(
            ["chezmoi", "execute-template"],
            input=template,
            capture_output=True,
            text=True,
            cwd=ROOT,
            check=True,
        ).stdout

        with tempfile.TemporaryDirectory() as tmp:
            modifier = Path(tmp) / "modify-config"
            modifier.write_text(rendered, encoding="utf-8")
            modifier.chmod(0o755)
            result = subprocess.run(
                [str(modifier)],
                input=existing_config,
                capture_output=True,
                text=True,
                check=False,
            )

        self.assertEqual(result.returncode, 0)
        self.assertEqual(
            result.stdout,
            (
                'model = "gpt-5.6-sol"\n'
                'model_reasoning_effort = "xhigh"\n'
                "\n"
                f'notify = ["{Path.home()}/.local/bin/codex-notify"]\n'
                "\n"
                '[plugins."sites@openai-bundled"]\n'
                "enabled = true\n"
            ),
        )


if __name__ == "__main__":
    unittest.main()
