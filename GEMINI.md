# 自律型10秒ミニゲーム工房 — 運用ルール (GEMINI.md)

このプロジェクトは、X（旧Twitter）向けの「10秒ブラウザミニゲーム」を自律的に企画・実装・テスト・公開・X自動投稿するための開発基盤です。本リポジトリで作業するすべてのAIエージェントは、以下のルールを厳守してください。

---

## 1. 企画立案ルール（最重要）

1. **コンセプト公式**：
   - ゲーム企画は必ず **「日常の身近な動作・あるある × 極端な物理挙動やインフレ要素」** の掛け合わせで考案すること。
   - 例：
     - 傘の水滴を切る × 遠心力で地球の裏側まで飛ばす物理インフレ
     - レジ袋をうまく開ける × 摩擦熱で指先がプラズマ化する
     - 満員電車でつり革につかまる × G（重力加速度）が指数関数的に増える
2. **体験設計**：
   - **10秒でルールが理解できる**こと（操作は「タップ」「長押し」「スワイプ／ドラッグ」のいずれか1〜2アクションに絞る）。
   - **1プレイ30秒以内**で決着し、思わず「もう一回！」とリトライしたくなる中毒性・手触り（効果演出・画面揺れ・数値インフレ・オチのあるコメント）を入れること。
   - Xでシェアしたくなる「笑える単位のスコア」や「絶妙な一言コメント」を用意すること。
3. **重複防止（必須チェック）**：
   - 企画を考える前に **必ず `games.json` を読み込み**、過去のゲームの `title`・`theme`・`mechanic`・`tags` を確認すること。
   - 既存のゲームとテーマ（日常あるある）および中核システム（操作・ルール）が重複しない完全に新しい企画にすること。

---

## 2. 実装ルール（厳守事項）

1. **ベーステンプレート必須利用**：
   - 新規ゲームは必ず `game_base_template.html` をコピーして `games/game_NNN.html`（3桁ゼロ埋め連番：`game_001.html`, `game_002.html`, ...）として作成すること。
2. **削除禁止要素**：
   - 以下の要素は **絶対に削除・無効化しないこと**：
     - `<head>` 内の Google Analytics 4（GA4）タグおよび `trackEvent()` 関数
     - `<head>` 内の Google AdSense ベースコードおよび最下部のバナー広告枠（`.ad-banner-wrapper`）
     - 画面上部・リザルト画面・フッターの回遊リンク（`index.html`・制作者Xアカウント・`privacy.html`）
     - 共通リザルト関数 `showResult(scoreText, commentText, customShareMessage)`
3. **編集対象範囲**：
   - 原則として `game_base_template.html` 内の `GAME_CONFIG`（`id`, `title`, `howTo`, `hashtags`）および `GAME LOGIC SECTION` 内のロジック、ならびに `<title>` / OGP メタタグのみをゲーム内容に合わせて書き換えること。
4. **単一HTML・外部アセット非依存**：
   - 各ゲームは単一HTMLファイルで完結させること。外部画像・外部音源ファイルは使わず、Canvas 2D描画（および必要に応じて Web Audio API によるプロシージャル効果音）で実装すること。
5. **スマホ・PC両対応**：
   - マウス・タッチ両方で動作するよう `pointerdown` / `pointermove` / `pointerup` を使用し、座標取得にはテンプレート組み込みの `getCanvasPos(canvas, event)` を用いること。
   - ゲーム終了時は必ず `showResult(scoreText, commentText, customShareMessage)` を1回だけ呼び出すこと（二重発火防止フラグを入れること）。

---

## 3. `games.json` の更新スキーマ

新規ゲームを登録する際は、`games.json` の `"games"` 配列末尾に以下の形式で追記すること。

```json
{
  "id": "game_001",
  "title": "ゲームのタイトル",
  "description": "1行で魅力と遊び方が伝わる紹介文",
  "theme": "日常の身近な動作・あるある（重複チェック用）",
  "mechanic": "操作方法と物理・インフレ要素（重複チェック用）",
  "emoji": "🎮",
  "accent_color": "#38bdf8",
  "path": "games/game_001.html",
  "tags": ["ワンタップ", "物理", "インフレ"],
  "created_at": "YYYY-MM-DD"
}
```

---

## 4. テスト・公開・X自動投稿・セキュリティルール

1. **自律テスト必須**：
   - 公開前に必ずローカルHTTPサーバーで配信し、ブラウザエージェントでタイトル表示 → プレイ開始 → 操作 → リザルト画面 → Xシェアリンク生成 → リトライの一連のフローを実際にクリック操作して検証し、コンソールエラーが0件であることを確認すること。
2. **X自動投稿（OAuth 2.0 User Context）**：
   - `scripts/post_to_x.py` は `.env` の `X_ACCESS_TOKEN`（OAuth 2.0 User Context）を使用して X API v2（`POST /2/tweets`）へ投稿する。
   - アクセストークンの有効期限（2時間）切れ（HTTP 401）を検出した場合は、`X_REFRESH_TOKEN`・`X_CLIENT_ID`・`X_CLIENT_SECRET` で自動的に再取得し、`.env` を更新した上で再試行する。
3. **機密情報の保護**：
   - `.env` ファイルや X OAuth 2.0 のトークン／シークレット類は絶対に Git にコミット・標準出力・ログ出力しないこと。
4. **環境設定**：
   - GitHub リポジトリ：`https://github.com/Ara4M/X_games.git`
   - 公開ベースURL：`https://Ara4M.github.io/X_games/`
   - 制作者XアカウントURL：`https://x.com/ponpokoponchiz`
   - GA4 測定ID：`G-XXXXXXXXXX`（取得後に `game_base_template.html`・`index.html` を置換）
   - Google AdSense ID：`ca-pub-XXXXXXXXXXXXXXXX` および `data-ad-slot`（取得後に `game_base_template.html`・`index.html` を置換）
