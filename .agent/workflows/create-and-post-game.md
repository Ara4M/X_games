---
description: 10秒ブラウザミニゲームの企画・実装・ブラウザ自律テスト・GitHub Pages公開・X自動投稿までを一気通貫で実行するワークフロー
---

# 10秒ミニゲーム自律制作＆X自動投稿ワークフロー

このワークフローは、`GEMINI.md` のルールに従って新作ミニゲームを1本制作し、テスト・公開・X投稿までを完遂するための標準手順です。

---

## ① 企画立案（重複チェック＆連番採番）

1. プロジェクトルートの `GEMINI.md` と `games.json` を読み込む。
2. `games.json` の `"games"` 配列を確認し、次に割り当てる連番ID（例：既存が0件なら `game_001`、既存最大が `game_003` なら `game_004`）を決定する。
3. 既存ゲームの `theme` と `mechanic` と重複しないように、**「日常の身近な動作・あるある × 極端な物理挙動やインフレ要素」** の掛け合わせで新作を1本企画する。
4. 以下を確定させる：
   - ゲームID（`game_NNN`）
   - タイトル（キャッチーで10文字〜18文字程度）
   - 1行の遊び方（10秒でルールがわかる表現）
   - 操作方法・物理／インフレ演出・30秒以内の終了条件
   - スコア単位とランク別コメント（3〜5段階）
   - Xシェア用カスタムメッセージ案

---

## ② `games/game_NNN.html` として実装

1. `game_base_template.html` をベースに `games/game_NNN.html` を作成する。
2. 以下の箇所を企画内容に合わせて更新する：
   - `<title>` および `<meta name="description">`, `og:title`, `og:description`
   - `window.GAME_CONFIG`（`id`, `title`, `howTo`, `hashtags`）
   - `GAME LOGIC SECTION` 内のCanvasゲームロジック（400x500の4:5論理座標で描画、`pointerdown` / `pointermove` / `pointerup` 対応、`getCanvasPos()` 利用）
3. ゲーム終了時に `showResult(scoreText, commentText, customShareMessage)` が確実に1回だけ呼ばれるように実装する。
4. セルフチェック：
   - GA4タグ・`trackEvent()` が残っているか
   - AdSenseベースコード・`.ad-banner-wrapper` が残っているか
   - 上部バー・リザルト・フッターの回遊リンク（`index.html`, 制作者X, `privacy.html`）が残っているか

---

## ③ ブラウザエージェントによる自律起動＆操作テスト

1. プロジェクトルートでローカルHTTPサーバーを起動する（例：`python -m http.server 8000`）。
2. ブラウザエージェントで `http://localhost:8000/games/game_NNN.html` を開き、以下を実際に操作して検証する：
   - タイトル画面が崩れず中央4:5枠内に表示され、ゲーム名・1行の遊び方・「プレイ開始」ボタンが見えること
   - 広告枠（`.ad-banner-wrapper`）がゲーム領域から離れて最下部に配置されていること
   - 「プレイ開始」ボタンをクリックし、ゲームが開始されること
   - Canvas上をクリック／ドラッグ等してゲームロジックが意図通り動作し、画面描画・スコア／演出が更新されること
   - ゲーム終了までプレイし、リザルト画面（スコア・コメント・Xポストボタン・リトライボタン・他ゲーム一覧ボタン）が正しく表示されること
   - Xポストボタンの `href` が `https://x.com/intent/tweet?...` 形式で正しく生成されていること
   - 「もう一回あそぶ」ボタンをクリックして状態が正しくリセットされ再プレイできること
   - ブラウザコンソールに未処理のJavaScriptエラーが1件も出ていないこと
3. 不具合が見つかった場合は `games/game_NNN.html` を修正し、再テストして全項目をパスさせる。
4. テスト完了後、ローカルHTTPサーバーを停止する。

---

## ④ `games.json` 更新とGitプッシュ（GitHub Pages公開）

1. `games.json` の `"games"` 配列の末尾に、今回作成した `game_NNN` のメタデータを追記する（JSON構文エラーがないか確認する）。
2. ポータルページ `index.html` で新着カードが正しく表示され、クリックで `games/game_NNN.html` に遷移できることを確認する。
3. `.env` などの機密ファイルがステージング対象に含まれていないことを `git status` で確認する。
4. 変更をコミット＆プッシュして GitHub Pages に公開する：
   ```bash
   git add games/game_NNN.html games.json
   git commit -m "feat: add game_NNN (<ゲームタイトル>)"
   git push origin main
   ```
5. （任意）GitHub Pages の反映を待ち、公開URL（`<public_base_url>games/game_NNN.html`）が疎通することを確認する。

---

## ⑤ `scripts/post_to_x.py` でXに自動投稿

1. 公開URLを `games.json` の `public_base_url` + `games/game_NNN.html` から組み立てる。
2. X向けのキャッチーな紹介文（100〜120文字以内、あるある感＋遊びたくなる一言＋ハッシュタグ）を作成する。
3. まず `--dry-run` で投稿本文を確認する：
   ```bash
   python scripts/post_to_x.py "<紹介文>" "<公開URL>" --hashtags "#10秒ミニゲーム #ブラウザゲーム" --dry-run
   ```
4. 問題がなければ `--dry-run` を外して本番投稿を実行する：
   ```bash
   python scripts/post_to_x.py "<紹介文>" "<公開URL>" --hashtags "#10秒ミニゲーム #ブラウザゲーム"
   ```
5. 出力された Tweet ID / URL と制作サマリーをユーザーに報告して完了とする。
