---
name: task-pr
description: >-
  把 dev 分支（或指定 commit）送審：切一條固定不動的快照分支 `pr/<名稱>`，讓 dev 可以繼續往前；
  算出相對目標分支的範圍（commit 數、檔案、衝突、主程式動到哪些檔），push 前做資安掃描，
  再依遠端類型產出送審：GitHub／GitLab 用 gh／glab 開 PR；檔案伺服器或裸 repo（沒有 PR 功能）
  就寫「PR 審查信」Gmail 草稿＋一段可貼到 Google Chat 的通知。
  當使用者說「開 PR」「送審」「create pull request」「PR 請同事審」「/task-pr」時使用。
  硬規則：不直接用 dev 分支開 PR（要快照分支）；push 要使用者明說；信件只建草稿不代寄；
  不自行合併 PR、不動目標分支。
metadata:
  version: "1.0.0"
---

# Task PR — 送審（快照分支＋PR 或審查信）

流程：**定範圍 → 建快照分支 → 盤點差異 → 資安掃描 → push（使用者點頭）→ 開 PR 或寫審查信／Chat 通知 → 回報與後續**。
全程用繁體中文跟使用者溝通；PR 標題與說明的語言依專案設定（預設繁中，commit 訊息原文照列）。

**專案設定**：專案 `CLAUDE.md` 的 `## task-workflow 設定` 讀這幾項（沒有就用括號內預設，並在回報裡說明用了預設）：
- `dev 分支`（`dev`）
- `PR 目標分支`（遠端的預設分支；遠端沒有 `main` 時問使用者）
- `PR 通知方式`（遠端是 GitHub／GitLab → 平台 PR；否則 → email 草稿＋Chat 文字）
- `敏感資料`、`git 身分`（沿用既有設定）

---

## 🚨 硬規則

1. **不拿 dev 分支直接開 PR**：PR 追蹤的是分支本身，dev 之後每次 push 都會跑進同一個 PR（範圍變大、審到一半內容變、合併時帶進未審內容）。一律從要送審的 commit 切快照分支 `pr/<名稱>`。
2. **push 要使用者明說**（「push」「建並 push」「開 PR」都算；只說「看看範圍」不算）。push 前一定先跑步驟 4 的資安掃描並把結果告訴使用者。
3. **信件只建草稿**（`create_draft`），收件人沒給就留空，請使用者自己按送出；不用 `send_message` 代寄、不加 cc／bcc 自己猜的人。Google Chat 沒有工具時只產出文字給使用者貼。
4. **不合併 PR、不動目標分支**（`main`／`bugfix` 等）；也不刪別人的分支。快照分支在 PR 合併後才問使用者要不要刪。
5. **送審內容不得含**：帳密／token、內網 IP、本機個人路徑（`C:\Users\<名字>`、`/home/<名字>`、job／暫存目錄）、個人 email、病患或客戶資料。審查信是給同事看的，描述「做了什麼、為什麼、怎麼驗」，不貼大段原始碼。
6. **本機 workflow 檔不進 PR**：`TODO.md`、`doc/`、`.claude/` 等若被專案設為本機檔，不得出現在快照分支的 diff；出現就停下回報。

---

## 步驟 1 — 定範圍

跟使用者確認三件事（有預設就直接用，一行列出來）：

```
▶ 送審範圍
【來源】<dev 分支> 的 <commit 短 hash>（預設：本機 dev 分支 HEAD；本機領先遠端時提醒）
【目標】<遠端>/<目標分支>
【名稱】pr/<名稱>（預設：最後一個任務代號小寫，例 pr/ps-19；多任務用 pr/<日期>）
```

- `git remote -v` 看遠端類型：`github.com`／`gitlab` → 平台 PR；UNC 路徑（`//server/...`）、`file://`、ssh 裸 repo → 沒有 PR 功能，走審查信。
- `git branch -r` 確認目標分支真的存在於遠端（常見：遠端沒有 `main`，只有 `bugfix`／`develop`）；不存在 → 列出遠端分支問使用者。

## 步驟 2 — 建快照分支

```bash
git branch pr/<名稱> <commit>
```

- 已有同名分支：指向同一 commit → 沿用；不同 → 停下問（更新快照會改變審查中的 PR）。
- 不切換分支，使用者留在原本的分支上。

## 步驟 3 — 盤點差異

```bash
git rev-list --count <遠端>/<目標>..pr/<名稱>      # 送審 commit 數
git rev-list --count pr/<名稱>..<遠端>/<目標>      # 目標有、快照沒有的（>0 可能衝突）
git log --reverse --format='%h %an | %s' <遠端>/<目標>..pr/<名稱>
git diff --stat <遠端>/<目標>...pr/<名稱> | tail -1
git diff --stat <遠端>/<目標>...pr/<名稱> -- <主程式目錄>
```

- 目標領先 > 0：試 `git merge-tree --write-tree <遠端>/<目標> pr/<名稱>`（git ≥ 2.38）看有無衝突；有衝突列出檔名，建議先把目標併回 dev 再重切快照。
- 送審 commit 數比使用者以為的多（例：dev 上還有更早未送審的任務）→ 明確告知，給兩個選項：①一起送；②從目標分支另切、cherry-pick 指定 commit。不自行決定。
- 把 commit 依任務代號或主題分組（建置／測試／功能／工具），作為說明的骨架。

## 步驟 4 — 資安掃描（push 前必做）

```bash
git diff <遠端>/<目標>...pr/<名稱> | grep -niE '<本機使用者名>|C:\\\\Users|/c/Users|/home/|@<公司網域>|password=|passwd|token=|secret|[0-9]{1,3}(\.[0-9]{1,3}){3}'
git diff --name-only <遠端>/<目標>...pr/<名稱> | grep -E '^(TODO\.md|doc/|\.claude/)'
```

- 每個命中都要判斷：規則說明、假資料（如 `FAKE_FOR_TEST`）、環境變數引用（`%VAR%`、`$VAR`）可接受；真值 → 停下回報，不 push。
- 回報時只說「命中 N 處，皆為 <類型>」，不把疑似帳密的內容印出來。

## 步驟 5 — push

使用者點頭後：

```bash
git push -u origin pr/<名稱>
git ls-remote origin pr/<名稱>      # 確認遠端指向預期 commit
```

## 步驟 6a — 平台 PR（GitHub／GitLab）

- `gh pr create --base <目標> --head pr/<名稱> --title "<標題>" --body-file <暫存檔>`（GitLab：`glab mr create`）。
- 說明格式同 6b 的信件內文（改 Markdown），結尾依專案的 attribution 規則。
- 回報 PR 網址。

## 步驟 6b — 沒有 PR 功能：審查信＋Chat 通知

**信件草稿**（Gmail `create_draft`；沒有 Gmail 工具 → 把主旨與內文印給使用者）：
- 主旨：`[PR] <專案>：pr/<名稱> → <目標>（<一句話內容>）請審`
- 內文（純文字，不用 Markdown）固定段落：
  1. 分支、commit、目標、範圍（commit 數、檔案數、增刪行數）、能否直接合併。
  2. 內容摘要：依步驟 3 的分組，每組一段：做了什麼、動到主程式哪些檔（沒動要明講）、commit 範圍。已知風險或被測試釘住的現況要點出來。
  3. 怎麼看：`git fetch`、`git log --oneline <目標>..<快照>`、`git diff --stat <目標>...<快照>`、建置與測試指令（從專案設定「測試指令」取）。
  4. 請特別看：2–3 點最需要人判斷的地方（建置設定、規範、資料格式）。
  5. 回覆方式與「審查期間快照分支固定不動，修改會另外 push 到這條分支」。
- 回報 `viewUrl`，提醒收件人要自己填。

**Chat 通知**（≤ 8 行，可直接貼）：標題行、分支與 commit、2–4 行重點、「詳細說明已寄 email」。

## 步驟 7 — 回報與後續

回報：快照分支與 commit、目標、範圍數字、資安掃描結果、PR 網址或草稿連結、Chat 文字。

並提醒後續做法：
- **審查要求修改**：在 `pr/<名稱>` 上改、push（PR 自動更新）；同一修正要回到 dev（cherry-pick，或合併後把目標併回 dev）。
- **合併後**：把目標分支併回 dev（`git merge <遠端>/<目標>`；若團隊用 squash／rebase 合併，commit hash 會變，不併回的話下一個 PR 會重複列出舊 commit）；問使用者要不要刪 `pr/<名稱>`（本機與遠端）。
- **dev 繼續開發**不受影響，可以照常 push。

---

## 版本紀錄

| 版號 | 日期 | 變更 |
|---|---|---|
| 1.0.0 | 2026-12-15 | 建立：從 PlanningStation 的 PS-19 送審經驗抽出（遠端為檔案伺服器、沒有 PR 功能；Frid 分支持續前進 → 固定快照分支 `pr/ps-19`；push 前資安掃描；Gmail 草稿＋Google Chat 文字） |
