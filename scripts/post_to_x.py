#!/usr/bin/env python3
"""
X (旧Twitter) 自動投稿スクリプト (X API v2 / OAuth 2.0 User Context + 自動リフレッシュ対応)

使い方:
  # 疎通確認（必要ならトークンを自動リフレッシュ）
  python scripts/post_to_x.py --verify

  # テスト表示（投稿せず本文を確認）
  python scripts/post_to_x.py "紹介文テキスト" "https://Ara4M.github.io/X_games/games/game_001.html" --dry-run

  # 本番投稿
  python scripts/post_to_x.py "紹介文テキスト" "https://Ara4M.github.io/X_games/games/game_001.html" --hashtags "#10秒ミニゲーム #ブラウザゲーム"
"""

from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path
from typing import Any


X_API_BASE = "https://api.x.com/2"
X_TWEETS_URL = f"{X_API_BASE}/tweets"
X_USERS_ME_URL = f"{X_API_BASE}/users/me"
X_OAUTH2_TOKEN_URL = f"{X_API_BASE}/oauth2/token"

REQUEST_TIMEOUT_SECONDS = 20

REQUIRED_ENV_KEYS = (
    "X_CLIENT_ID",
    "X_ACCESS_TOKEN",
    "X_REFRESH_TOKEN",
)


def configure_stdio() -> None:
    """Windows環境での日本語出力文字化けを防止する。"""
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            try:
                stream.reconfigure(encoding="utf-8")
            except Exception:
                pass


def is_placeholder(value: str) -> bool:
    v = value.strip()
    return (not v) or v.startswith("your_") or ("ここに" in v)


def load_credentials(env_path: Path) -> dict[str, str]:
    """プロジェクトルートの .env から X OAuth 2.0 認証情報を読み込む。"""
    try:
        from dotenv import dotenv_values
    except ImportError as exc:
        raise RuntimeError(
            "python-dotenv がインストールされていません。`pip install -r requirements.txt` を実行してください。"
        ) from exc

    file_values = dotenv_values(env_path) if env_path.exists() else {}

    def get_val(key: str) -> str:
        raw = file_values.get(key)
        if raw is None or not str(raw).strip():
            raw = os.getenv(key, "")
        return str(raw).strip()

    creds = {
        "X_CLIENT_ID": get_val("X_CLIENT_ID"),
        "X_CLIENT_SECRET": get_val("X_CLIENT_SECRET"),
        "X_ACCESS_TOKEN": get_val("X_ACCESS_TOKEN"),
        "X_REFRESH_TOKEN": get_val("X_REFRESH_TOKEN"),
    }

    missing = [k for k in REQUIRED_ENV_KEYS if is_placeholder(creds[k])]
    if missing:
        raise ValueError(
            "X API (OAuth 2.0) の認証情報が未設定またはプレースホルダのままです: "
            + ", ".join(missing)
            + f"\n`.env.example` を参考に `{env_path}` を設定してください。"
        )
    return creds


def save_tokens_to_env(env_path: Path, access_token: str, refresh_token: str | None) -> None:
    """更新されたアクセストークン・リフレッシュトークンを .env に安全に書き戻す。"""
    from dotenv import set_key

    if not env_path.exists():
        env_path.write_text("", encoding="utf-8")

    set_key(str(env_path), "X_ACCESS_TOKEN", access_token, quote_mode="never")
    if refresh_token:
        set_key(str(env_path), "X_REFRESH_TOKEN", refresh_token, quote_mode="never")


def refresh_oauth2_tokens(creds: dict[str, str], env_path: Path) -> dict[str, str]:
    """
    リフレッシュトークンを使って新しい OAuth 2.0 アクセストークン・リフレッシュトークンを取得し、
    .env を自動更新する。
    """
    import requests

    client_id = creds["X_CLIENT_ID"]
    client_secret = creds.get("X_CLIENT_SECRET", "")
    refresh_token = creds["X_REFRESH_TOKEN"]

    data = {
        "grant_type": "refresh_token",
        "refresh_token": refresh_token,
        "client_id": client_id,
    }
    headers = {
        "Content-Type": "application/x-www-form-urlencoded",
    }

    # Confidential Client（Client Secret あり）は Basic 認証を付与
    auth = (client_id, client_secret) if client_secret and not is_placeholder(client_secret) else None

    resp = requests.post(
        X_OAUTH2_TOKEN_URL,
        data=data,
        headers=headers,
        auth=auth,
        timeout=REQUEST_TIMEOUT_SECONDS,
    )

    if resp.status_code != 200:
        detail = _safe_error_detail(resp)
        raise RuntimeError(
            f"OAuth 2.0 トークンのリフレッシュに失敗しました (HTTP {resp.status_code}): {detail}"
        )

    payload = resp.json()
    new_access = (payload.get("access_token") or "").strip()
    new_refresh = (payload.get("refresh_token") or "").strip() or refresh_token

    if not new_access:
        raise RuntimeError("トークンリフレッシュ応答に access_token が含まれていません。")

    save_tokens_to_env(env_path, new_access, new_refresh)
    updated = dict(creds)
    updated["X_ACCESS_TOKEN"] = new_access
    updated["X_REFRESH_TOKEN"] = new_refresh
    return updated


def _safe_error_detail(resp: Any) -> str:
    """エラー詳細を安全に抽出する（機密情報は出さない）。"""
    try:
        body = resp.json()
        if isinstance(body, dict):
            parts = []
            for key in ("title", "detail", "error", "error_description"):
                if body.get(key):
                    parts.append(f"{key}={body[key]}")
            if body.get("errors"):
                parts.append(f"errors={body['errors']}")
            if parts:
                return "; ".join(parts)
            return str(body)
    except Exception:
        pass
    return (resp.text or "").strip()[:300]


def request_with_auto_refresh(
    method: str,
    url: str,
    creds: dict[str, str],
    env_path: Path,
    *,
    json_body: dict[str, Any] | None = None,
) -> tuple[Any, dict[str, str]]:
    """
    X API v2 へ OAuth 2.0 Bearer トークンでリクエストを送信する。
    401 Unauthorized（トークン期限切れ）の場合は自動的にリフレッシュして1回だけ再試行する。
    """
    import requests

    def _send(access_token: str):
        headers = {
            "Authorization": f"Bearer {access_token}",
            "Content-Type": "application/json",
        }
        return requests.request(
            method=method,
            url=url,
            headers=headers,
            json=json_body,
            timeout=REQUEST_TIMEOUT_SECONDS,
        )

    resp = _send(creds["X_ACCESS_TOKEN"])
    if resp.status_code == 401:
        print("アクセストークンの有効期限切れを検出しました。リフレッシュトークンで再取得します...")
        creds = refresh_oauth2_tokens(creds, env_path)
        print(".env のトークンを更新しました。リクエストを再試行します...")
        resp = _send(creds["X_ACCESS_TOKEN"])

    return resp, creds


def build_post_text(description: str, url: str, hashtags: str | None = None) -> str:
    """紹介文・URL・ハッシュタグからポスト本文を組み立てる。"""
    parts = [description.strip()]
    if hashtags and hashtags.strip():
        parts.append(hashtags.strip())
    if url.strip():
        parts.append(url.strip())
    return "\n\n".join(p for p in parts if p)


def parse_args(argv: list[str]) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="X API v2 (OAuth 2.0 User Context) でミニゲームの紹介文と公開URLを自動投稿します。"
    )
    parser.add_argument(
        "message",
        nargs="?",
        help="Xに投稿する紹介文（--text でも指定可能）",
    )
    parser.add_argument(
        "url",
        nargs="?",
        help="ゲームの公開URL（--url でも指定可能）",
    )
    parser.add_argument(
        "--text",
        dest="text_opt",
        help="紹介文（名前付き引数版）",
    )
    parser.add_argument(
        "--url",
        dest="url_opt",
        help="公開URL（名前付き引数版）",
    )
    parser.add_argument(
        "--hashtags",
        default="",
        help="末尾に付与するハッシュタグ（例: '#10秒ミニゲーム #ブラウザゲーム'）",
    )
    parser.add_argument(
        "--env-file",
        default="",
        help=".env ファイルのパス（省略時はプロジェクトルートの .env）",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="実際には投稿せず、送信予定の本文のみを表示する",
    )
    parser.add_argument(
        "--verify",
        action="store_true",
        help="X API v2 (/2/users/me) で認証疎通を確認する（期限切れなら自動リフレッシュ）",
    )
    parser.add_argument(
        "--refresh",
        action="store_true",
        help="トークンを強制リフレッシュして .env を更新する",
    )
    return parser.parse_args(argv)


def main(argv: list[str]) -> int:
    configure_stdio()
    args = parse_args(argv)

    project_root = Path(__file__).resolve().parent.parent
    env_path = Path(args.env_file) if args.env_file else project_root / ".env"

    if args.refresh:
        try:
            creds = load_credentials(env_path)
            refresh_oauth2_tokens(creds, env_path)
            print("トークンをリフレッシュし、.env を更新しました。")
            return 0
        except Exception as exc:
            print(f"リフレッシュエラー: {exc}", file=sys.stderr)
            return 1

    if args.verify:
        try:
            creds = load_credentials(env_path)
            resp, _ = request_with_auto_refresh("GET", X_USERS_ME_URL, creds, env_path)
            if resp.status_code != 200:
                print(
                    f"X API 認証確認失敗 (HTTP {resp.status_code}): {_safe_error_detail(resp)}",
                    file=sys.stderr,
                )
                return 1
            user = resp.json().get("data") or {}
            print(f"X API OAuth 2.0 認証OK: @{user.get('username')} (id={user.get('id')})")
            return 0
        except Exception as exc:
            print(f"認証確認エラー: {exc}", file=sys.stderr)
            return 1

    description = args.text_opt if args.text_opt is not None else args.message
    url = args.url_opt if args.url_opt is not None else args.url

    if not description or not url:
        print(
            "エラー: 紹介文と公開URLの両方を指定してください。\n"
            '例: python scripts/post_to_x.py "新作ミニゲーム公開！" "https://Ara4M.github.io/X_games/games/game_001.html"',
            file=sys.stderr,
        )
        return 2

    post_text = build_post_text(description, url, args.hashtags)

    if args.dry_run:
        print("=== DRY RUN (実際には投稿しません) ===")
        print(post_text)
        print("======================================")
        return 0

    try:
        creds = load_credentials(env_path)
        resp, _ = request_with_auto_refresh(
            "POST",
            X_TWEETS_URL,
            creds,
            env_path,
            json_body={"text": post_text},
        )
    except Exception as exc:
        print(f"X API 投稿エラー: {exc}", file=sys.stderr)
        return 1

    if resp.status_code not in (200, 201):
        print(
            f"X API 投稿失敗 (HTTP {resp.status_code}): {_safe_error_detail(resp)}",
            file=sys.stderr,
        )
        return 1

    tweet_data = (resp.json() or {}).get("data") or {}
    tweet_id = tweet_data.get("id")
    print("X への投稿が完了しました！")
    if tweet_id:
        print(f"Tweet ID: {tweet_id}")
        print(f"URL: https://x.com/i/web/status/{tweet_id}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
