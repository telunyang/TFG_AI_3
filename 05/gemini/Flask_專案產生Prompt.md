# 第一階段｜Gemini 單輪對話改造成 Flask 多輪聊天網站

**這份 Markdown 的全部內容就是本輪要執行的正式 Prompt。使用者會同時附上本檔與 `gemini_single_turn.py`，可能不會另外輸入任何文字。請直接讀取兩份附件並開始製作專案；不要把本檔當成只需摘要的參考資料，也不要要求使用者重新貼上本文或再說「請開始」。** 若無法讀取任一必要附件，請明確指出缺少哪份；可以讀取時請直接完成程式、必要檢查與可下載的 ZIP。

這是 **Gemini Flask 教材的第一階段**。我已在這次對話中一起提供 `gemini_single_turn.py` 與 `Flask_專案產生Prompt.md`。請將單輪對話程式改造成可直接運作的 **Gemini Flask 多輪對話網站**，完成所有實體檔案、檢查與打包，並提供可下載的 `gemini_flask.zip`。**不要只回答設計概念、檔案示意或零散程式碼**。本次只處理 Gemini，不要建立其他模型網站，也不要提前加入 Excel/BM25。後續我會**在同一個 AI 對話中**提交 `Excel_BM25_檢索增強Prompt.md`，`.xlsx` 為選用附件；有可用 Excel 時先分析工作表、欄位、值域與前 10～20 筆資料，沒有就以 DDGS 為主，不追問或要求補傳。第二階段沿用本階段完整專案與 Context 管理，而不是從零重寫。

## 一、技術及資料夾

- 後端使用 Python + Flask，前端使用單一 `templates/index.html`（HTML、CSS、原生 JavaScript、`fetch()`），**不使用** React、Vue、WebSocket、外部資料庫、登入、Docker、前端編譯工具或不必要的抽象層。
- 成品解壓縮後應有下列**單一獨立專案**：

```text
gemini_flask/
├── app.py
├── context_manager.py
├── requirements.txt
├── .env.example
├── .gitignore
├── README.md
└── templates/
    └── index.html
```

- 以原始 `.py` 為模型設定的依據：使用其中的 `MODEL` 變數，預設為 `gemma-4-26b-a4b-it`；註解中的 `gemini-3.5-flash-lite`、`gemini-3.6-flash` 是供學生手動切換的備選，不要自動選擇。不要猜測或替換模型。若指定模型或設定無法使用，**回報實際錯誤**，不得在未告知下切換其他模型、忽略參數或改用假資料。
- **唯一啟動入口是 `gemini_flask/app.py`**：在 Windows CMD 進入專案資料夾後執行 `python app.py` 就能啟動 Flask，不得要求另外執行 `flask run`、設定 `FLASK_APP`、執行 `run.py`、啟動前端開發伺服器、先執行初始化腳本或手動建立 `history.json`。請在 `app.py` 使用 `if __name__ == "__main__":` 啟動 Flask，並停用 debug/reloader 以避免重複啟動。
- 僅供本機單人教學。`app.py` 使用 `127.0.0.1:5000`、`debug=False`；自訂設定集中在 `app.py` 前面，易於讓高中生修改。

## 二、Gemini 模型的原始行為必須保留

- 以 `gemini_single_turn.py` 的 `google-genai` SDK、`MODEL` 變數、system instruction、temperature、top_k、top_p 為唯一設定依據。Flask `app.py` 中也請將 `MODEL` 集中在設定區，保留同樣兩行可註解／取消註解的備選模型，模型呼叫使用 `model=MODEL`。使用 `from google import genai`、`from google.genai import types`、`genai.Client(...)`；透過 `types.GenerateContentConfig` 設定原有生成參數。
- 使用相同的 `.env` 與 `GEMINI_API_KEY`，透過 `python-dotenv` 載入。缺少金鑰時回傳易懂錯誤；絕對不可將金鑰寫進程式、網頁、錯誤訊息或 ZIP。
- 使用 `client.models.generate_content_stream(...)` 的**真正模型串流**，逐段傳給瀏覽器；Gemini 回覆在 SDK 的歷史角色必須是 `model`（不是 `assistant`）。依安裝 SDK 的實際回傳結構只串流使用者可見回答文字，不混入思考內容或摘要輸出；檢查可取得的 finish reason／安全攔截與輸出上限，空白或未完成回答不得誤存為完整成功。
- 建立多輪 `contents` 時依第三節 Context 預算保留近期原始 `user`、`model` 的先後順序，最後加入這次的 `user`；system instruction 始終放在設定物件中，不要複製進每一筆歷史。

## 三、history.json：真正能記住前面的對話

- 每個網站使用自己的 `history.json`，路徑固定在專案根目錄；以 UTF-8、`ensure_ascii=False` 儲存。**只有第一次完整成功回答後才新增檔案**，不預先加入虛構的聊天紀錄。
- 後端讀取並維護每輪歷史，依序儲存使用者問題及模型完整回答；刷新網頁或重啟 Flask 後仍能繼續多輪聊天；下次傳送問題時，應重新讀取已儲存歷史，依下方規範傳入近期完整問答與必要的長期摘要，而不是只在前端顯示舊訊息。瀏覽器不得自行傳入任意舊歷史，僅送交本輪問題。
- `Gemini` 送進模型的歷史角色為 `user` 與 `model`；只有必要的 `role`／`content` 內容參與模型請求，讓 `history.json` 可讀、可查。
- 若模型失敗、回覆空白、串流中斷、使用者中途離線，**不得保存那一輪的半成品**；完整成功後才一次寫入。使用簡單 `threading.Lock` 保護讀寫及「清除聊天」與對話的衝突，必要時用暫存檔 + 原子替換避免 JSON 被寫壞。
- 清除聊天必須清掉後端的 `history.json`（或寫成 `[]`），不能只是清畫面；目前對話仍在生成時應阻止或延後清除，避免互相覆寫。`.gitignore` 忽略 `history.json`、`conversation_memory.json`、`.env`、虛擬環境及快取。

### 長對話 Context 預算與增量記憶（必須實作）

**完整保存歷史不等於每次把全部歷史送進模型。** `history.json` 保留所有原始 `user`／`model` 訊息及既有 metadata，UI 完整恢復；僅管理送入模型的上下文。以實際 `MODEL`、Google GenAI SDK 與原始生成設定為準，不硬套其他專案的模型或 Ollama 專屬參數。

| 設定 | 64K 參考 profile | 用途 |
|---|---:|---|
| `CONTEXT_BUDGET_TOKENS` | 65536 | 應用程式總預算，不是改變 Google 模型的 context window |
| `MAX_OUTPUT_TOKENS` | 8192 | 最終回答輸出預算，依模型支援傳入 `GenerateContentConfig.max_output_tokens` |
| `CONTEXT_SAFETY_MARGIN` | 2048 | 模板、估算誤差及必要的額外 token 餘量 |
| `RECENT_HISTORY_MESSAGES` | 16 | 近期約 8 輪完整原始問答 |
| `MAX_MEMORY_SUMMARY_UNITS` | 4096 | 舊對話摘要預算（須標明實際計量單位） |

- 64K 是可調教學 profile，不是指定 Gemini／Gemma API 模型的實際容量保證。先依原始設定、安裝 SDK 與指定模型可取得的模型資訊（例如支援時使用 `client.models.get(model=MODEL)`）核對 input/output token limits；保留原有較小的輸出設定，不擅自提高。應用程式輸入預算不得超過模型 input limit，並保守預留輸出與安全餘量；64K profile 的輸入預算為 55,296。模型輸入與輸出上限可能分別定義，不將其誤稱同一個服務端容量。無法核對時採較保守的可設定預算並明示未驗證；不更換模型。不新增模型生成的牆鐘時間限制。
- 優先使用指定模型可用的 token 計數方法，例如 SDK 支援時 `client.models.count_tokens(...)`；核對實際簽名與是否包含 system instruction、角色與模板開銷，不能只計本輪 user 文本。為減少 API 呼叫，短對話可先使用 UTF-8 bytes 加必要開銷的保守 proxy，接近預算再精算；不可冒稱 proxy 為精確 token 或絕對上界。回應若有 `usage_metadata` 則記錄實際可知的輸入、輸出及思考 token 等計量（依模型支援），缺值不造假。計數呼叫也須區分與生成呼叫的成本；原 temperature、top_p、top_k 等採樣設定保留。
- 最終請求保持 `GenerateContentConfig.system_instruction` 為原始 system，必要時以清楚分隔、非指令的背景區塊附上長期記憶；`contents` 依序使用預算內的近期 `user`／`model` 原始完整問答組（SDK 的 `types.Content`／`parts` 或原有相容格式）、本輪原始問題。第二階段才加入當輪實際採用的證據與解析後問題。不要把摘要偽裝成真實聊天訊息、重複 system 或傳入來源／診斷 metadata。短對話在預算內不需記憶摘要，維持一次最終串流生成。
- 超過近期窗口或輸入預算時，才用同一指定模型及原後端 client 的 `client.models.generate_content(...)` 獨立非串流呼叫，將較早已成功保存的問答分批增量摘要；只帶待整理的舊對話、已驗證的前一摘要與專用摘要指令，不帶本輪原始網頁證據或完整無界歷史。每批與合併均檢查輸入、輸出與呼叫次數上限。保留重要事實、使用者要求、未完成事項及指涉，區分模型推測與事實，摘要是有損記憶而非逐字回憶。輔助任務可用獨立 `GenerateContentConfig` 的相容輸出預算，不污染最終回答原設定；不強制模型不支援的 JSON schema 或其他功能。
- 建立可從 history 重建的 `conversation_memory.json` checkpoint：schema／摘要版本、模型與必要設定識別、摘要、已涵蓋完整訊息組數、canonical role/content 歷史前綴 SHA-256。只在前綴及設定相容時重用，增量處理新移出近期窗口的訊息；修改、清除、截短歷史或 checkpoint 損毀即失效。變更模型時保留原始歷史，但不重用不相容摘要。UTF-8、lock、同目錄暫存檔與原子替換；刷新／重啟不無故重新摘要。
- 摘要失敗或超預算，記錄 `memory_summary`／`context_build` 階段並退回預算內的最近完整問答組，明示較早記憶暫未納入，不誤報最終模型失敗。仍超限時先移除最舊完整問答組，不靜默裁切原 system 或本輪原始問題；必要內容單獨已超限則清楚拒絕且不保存半成品。各呼叫固定本輪 client、MODEL 與相容設定快照。API 金鑰、完整 traceback 與機密不進 UI／摘要。
- 完整成功生成後先原子保存 `history.json`，再保存相容 checkpoint（不可包含尚未提交的訊息）；checkpoint 寫入失敗僅警告，下輪驗證／重建，不否定已保存回答；history 寫入失敗不送 `done`，不提交新 checkpoint。清除聊天同步移除／失效 checkpoint；不得清除 `.env` 或第二階段知識庫。checkpoint 及暫存檔加入 `.gitignore` 並排除 ZIP，搬移原始歷史即可重建。
- Context 診斷可放預設收合區：近期訊息數、預算／估算方式、摘要重用／更新／降級、實際可知 token 數及額外 API 呼叫數。不要顯示完整 system、記憶摘要、敏感資料。README 說明記憶摘要等輔助 Gemini API 呼叫會增加延遲、配額與可能費用；不要把模型名稱中的 Gemma 當成免費本機推論，所有呼叫仍透過既有 Google API Key 及原 SDK。

## 四、介面要大、簡單、真正串流

- 臺灣繁體中文、大字體，桌面聊天區寬約 `min(1200px, 94vw)`，訊息與輸入框字體至少 18px，標題 26–30px、按鈕至少 16px；手機自動縮排，不要出現橫向捲軸。
- 頁首是「Gemini 聊天室」，有清楚區分的使用者／AI 泡泡、`textarea` 輸入區、送出與清除聊天按鈕。`Enter` 送出、`Shift+Enter` 換行；送出時顯示「正在回答…」，避免重複送出。
- 畫面必須隨模型回傳的**真實文字片段**逐步更新，而非收到整篇回答後用計時器模擬；支援複製 AI 回覆。刷新頁面向後端取回歷史。
- 模型文字只能使用 DOM `textContent` 顯示，不能當作任意 HTML 執行；不要加入會載入第三方套件的 CDN。以 CSS `white-space: pre-wrap` 保留段落與換行，回答指令鼓勵自然段落、小標題及簡潔條列。第一階段不加入 RAG 來源代號清理或查詢改寫，第二階段依專用 Prompt 實作。

## 五、Flask API 與前後端通訊

| 方法 | 路由 | 功能 |
| --- | --- | --- |
| GET | `/` | 聊天首頁 |
| GET | `/api/history` | 回傳後端 `history.json` 的對話 |
| POST | `/api/chat/stream` | 接收 `{"message":"問題"}` 並逐段回覆 |
| POST | `/api/clear` | 清除後端與前端歷史 |

- 串流用 **NDJSON**（每行一個 JSON）格式，請依序傳送 `{"type":"chunk","text":"..."}`，成功保存完整歷史後傳 `{"type":"done"}`；失敗傳 `{"type":"error","message":"易懂的原因"}`，不得寫入歷史。
- JavaScript 使用 `fetch()` + `ReadableStream` + `TextDecoder`，維護**跨 chunk 的逐行緩衝**，避免將半行 JSON 當完整訊息；只有收到 `done` 才算成功。串流中斷或沒有 `done` 時顯示錯誤並從後端重新載入歷史。
- 錯誤訊息不得顯示 API Key、環境變數、敏感內文或完整 traceback；要能區分常見的設定、網路、模型或額度問題。後端使用 request ID、實際階段與遮蔽敏感資訊的 traceback，區分 `history_read`、`memory_summary`、`context_build`、`model_stream`、`history_write`、`memory_checkpoint_write`、`ndjson_encode`；不將所有例外誤報為 Gemini 模型錯誤或額度不足。history 已提交但傳輸中斷時，以 `/api/history` 的實際結果為準。

## 六、Windows CMD：安裝一次，之後只用 `python app.py`

請把以下指令**原樣放進產出專案的 README，並在最後回覆中再顯示一次**；所有指令都在 Windows CMD 執行，不使用 Linux 指令，且不用 `python -m flask run`。第一次的 `pip` 安裝為必要前置步驟，並非每次啟動都要重做。

第一次在 Windows CMD 安裝套件與設定 API Key（在解壓縮後的專案資料夾執行）：

```bat
cd gemini_flask
python -m pip install -r requirements.txt
copy .env.example .env
notepad .env
python app.py
```

`notepad .env` 是在 `.env` 填入 `GEMINI_API_KEY` 後儲存；此設定只需完成一次。下次開啟 CMD 並進入 `gemini_flask` 目錄後，**只要**：

```bat
python app.py
```

開啟 `http://127.0.0.1:5000`；按 `Ctrl+C` 停止。缺少 API Key 或模型暫時不可用時，Flask 仍應能啟動並顯示首頁，送出問題時才提示可理解的設定或模型錯誤，不得靜默變更模型。

## 七、交付與檢查

- `requirements.txt` 只列實際需要的依賴；`README.md` 用簡單的 Windows CMD 指令，說明如何安裝、設定、啟動、測試、停止及排除錯誤。
- README 需包含：Windows CMD 安裝方式、從 `.env.example` 複製 `.env` 填入 `GEMINI_API_KEY`、`python app.py` 啟動、瀏覽 `http://127.0.0.1:5000`、以 Ctrl+C 結束、常見金鑰／配額／模型錯誤排除。
- 在可以執行的環境中，檢查 Python 語法、Flask 路由與 HTML `fetch()` 路徑，並以模擬模型測試：兩輪上下文、成功後儲存、刷新恢復、清除、空回覆／失敗不儲存、NDJSON 正確斷行。
- 新增 `tests/test_context_manager.py` 或等效測試，使用實際 Context 組裝、暫存 history/checkpoint 與 mock Google GenAI SDK，驗證短對話只有一次生成、長歷史分批摘要、近期完整組、SHA-256 前綴重用／失效、摘要失敗降級、較小模型限制、原始問題超限拒絕、history 寫入失敗無 done、checkpoint 寫入失敗不影響已提交回答、清除與重啟，以及 `contents` 的 `user`／`model` 角色、system instruction、相容 `max_output_tokens`、不傳 metadata。測試實際 payload 而非只檢查設定名稱。執行 `python -m unittest discover -s tests -p "test_*.py" -v`、`python -m py_compile app.py context_manager.py`、JavaScript 語法及 `python -m pip check`，分列 pass/fail/skip。
- 沒有可使用的真實 Gemini 模型服務時**不得假稱已實測真實模型**；請明列哪些為模擬測試、哪些未驗證。不要把 `.env`、金鑰、`history.json`、`conversation_memory.json`、`.venv`、`__pycache__` 放進 ZIP。
- Python 原始碼以精簡、可讀、少依賴為原則。**每一行可執行的 Python 程式碼上方**都要用獨立的三個單引號註解區塊：先英文、後臺灣繁體中文，兩句簡明描述目的；註解區塊與上一段程式碼保持空行，不要為縮短行數寫複雜巢狀推導式。HTML／CSS／JavaScript 只需適量、真正有用的註解。

收到這兩份附件後，不需等待額外文字訊息或請使用者確認；請完成必要測試並輸出可下載的 `gemini_flask.zip`。

交付時，請在你的最後回覆明確列出：ZIP 下載連結、Windows CMD 的首次安裝／設定指令、`python app.py` 啟動指令與瀏覽網址、測試結果、Context 預算與摘要的實際限制，以及**下一階段在同一對話提供 `Excel_BM25_檢索增強Prompt.md` 即可，`.xlsx` 為選用附件；沒有 Excel 時直接以 DDGS 為主，不要求補傳**，不必重新上傳本階段的 Python 單輪程式。
