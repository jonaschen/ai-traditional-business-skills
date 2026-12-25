# 傳統產業的 AI skills

幫忙碌的老闆和負責人，把 AI 用進自己的工作。不需要懂 AI，也不需要會寫程式。

這裡的每一份 skill 都來自真實的顧問案件。方向只有一個：**教對方自己有效地用 AI，不是替他用。**

## 你想做什麼？

| 你的情況 | 用這個 |
| --- | --- |
| 事情很多很亂，想知道 AI 能幫哪一件 | [ai-adoption-coach](skills/ai-adoption-coach/SKILL.md)　AI 導入顧問 |
| 這件事只有我會，不知道怎麼教別人 | [experience-interviewer](skills/experience-interviewer/SKILL.md)　經驗訪談 |
| 在國外做生意，想看別人怎麼走過來 | [foreign-business-stories](skills/foreign-business-stories/SKILL.md)　每日外商故事 |
| 在越南開食品公司，手續一團亂 | [vietnam-setup-helper](skills/vietnam-setup-helper/SKILL.md)　越南開業手續助手 |
| 我是顧問，要幫別人導入 AI | [trade-ai-integrator](skills/trade-ai-integrator/SKILL.md)　AI 整合者 |
| 案件做完了，想把學到的留下來 | [case-librarian](skills/case-librarian/SKILL.md)　案例館員 |

接下來會放什麼、什麼樣的 skill 才會收進來，寫在 [Plan.md](Plan.md)。

## 怎麼用

**最簡單：複製貼上。** 打開上面任一份 `SKILL.md`，全部複製，貼到 Claude 或 Gemini 的新對話，再說你的情況。前四份都可以這樣用。

**每天都要用：安裝成 skill。**

- Claude 網頁或桌面版：把整個 skill 資料夾壓成 ZIP，在設定裡的 skills 頁面上傳。
- Claude Code：把整個資料夾複製到專案的 `.claude/skills/`，或個人的 `~/.claude/skills/`。

選單的名稱和位置會變，以你畫面上看到的為準。`trade-ai-integrator` 和 `case-librarian` 會讀寫檔案，適合用 Claude Code。

### 例子：每日外商故事

> 你：今天的故事。我在泰國清邁開 3D 列印工作室，最近在煩要不要請第一個員工。

它會上網找一個真的在當地做過生意的人，講他遇到什麼、怎麼決定、後來怎樣；再查裡面的規定現在變了沒有；最後給你一句心得，和一件十分鐘能查的事。

### 例子：開啟案例館

```
python3 skills/case-librarian/scripts/library.py init  ~/my-library
python3 skills/case-librarian/scripts/library.py serve ~/my-library
```

瀏覽器會打開書架、關聯圖和待辦。只需要 Python 3，資料都留在你的電腦。

## 使用前請知道

- **法規、稅務、補助會變。** 檔案裡寫了查證日期，超過日期就當成線索。要簽名、付錢、送件之前，問當地的專業人士。
- **AI 會查到舊版的規定。** 我們測試時真的發生過，重要的事請自己打開出處對一次。
- 不要貼護照號碼、銀行帳號、密碼、完整合約、客人個資和配方。
- 目前只在 Claude 上測過，還沒有在 Gemini 上完整測試。
- 這裡只有方法。案例館的館藏和案件內容不會放上來。

## 聯絡

用了有問題、覺得哪裡不對，或想聊聊你的情況，都歡迎[在這裡留言](https://github.com/jonaschen/ai-traditional-business-skills/issues/new?template=message.md)。需要先登入 GitHub 帳號（免費）。

**留言是公開的。** 請不要寫客人個資、合約、配方或帳號。

## 授權

採用 [MIT 授權](LICENSE)：可以自由使用、修改、分享，也可以用在生意上，只要保留原本的授權聲明。內容照現況提供，不保證正確，使用結果由使用者自己負責。
