# 第一階段｜Ollama 單輪對話改造成 Flask 多輪聊天網站

**這份 Markdown 的全部內容就是本輪要執行的正式 Prompt。使用者會同時附上本檔與 `ollama_single_turn.py`，可能不會另外輸入任何文字。請直接讀取兩份附件並開始製作專案；不要把本檔當成只需摘要的參考資料，也不要要求使用者重新貼上本文或再說「請開始」。** 若無法讀取任一必要附件，請明確指出缺少哪份；可以讀取時請直接完成程式、必要檢查與可下載的 ZIP。

這是 **Ollama Flask 教材的第一階段**。我已在這次對話中一起提供 `ollama_single_turn.py` 與 `Flask_專案產生Prompt.md`。請將單輪對話程式改造成可直接運作的 **Ollama Flask 多輪對話網站**，完成所有實體檔案、檢查與打包，並提供可下載的 `ollama_flask.zip`。**不要只回答設計概念、檔案示意或零散程式碼**。本次只處理 Ollama，不要建立其他模型網站，也不要提前加入 Excel/BM25。後續我會**在同一個 AI 對話中**，提交 `Excel_BM25_檢索增強Prompt.md`，`.xlsx` 為選用附件；有 Excel 時分析工作表、欄位、值域與前 10～20 筆資料，沒有 Excel 時直接以 DDGS 為主，不追問或要求補傳。第二階段沿用本階段完整 Flask 專案與 Ollama 網頁連線設定，而不是從零重寫。

## 一、技術及資料夾

- 後端使用 Python + Flask，前端使用單一 `templates/index.html`（HTML、CSS、原生 JavaScript、`fetch()`），**不使用** React、Vue、WebSocket、外部資料庫、登入、Docker、前端編譯工具或不必要的抽象層。
- 成品解壓縮後應有下列**單一獨立專案**：

```text
ollama_flask/
├── app.py
├── context_manager.py
├── requirements.txt
├── .gitignore
├── README.md
└── templates/
    └── index.html
```

- 以原始 `.py` 為模型設定的依據，不要猜測或替換模型。若指定模型或設定無法使用，**回報實際錯誤**，不得在未告知下切換其他模型、忽略參數或改用假資料。
- **唯一啟動入口是 `ollama_flask/app.py`**：在 Windows CMD 進入專案資料夾後執行 `python app.py` 就能啟動 Flask，不得要求另外執行 `flask run`、設定 `FLASK_APP`、執行 `run.py`、啟動前端開發伺服器、先執行初始化腳本或手動建立 `history.json`。請在 `app.py` 使用 `if __name__ == "__main__":` 啟動 Flask，並停用 debug/reloader 以避免重複啟動。
- 僅供本機單人教學。`app.py` 使用 `127.0.0.1:5001`、`debug=False`；自訂設定集中在 `app.py` 前面，易於讓高中生修改。

## 二、Ollama 模型的原始行為必須保留

- 以 `ollama_single_turn.py` 的 `ollama.Client`、`host`、`timeout`、模型名稱、system 內容、`keep_alive`、`think`、`options` 為依據，不要換成另一種 SDK 或擅自更換模型；僅依下方 Context 規範管理 context 與輸出預算，其餘設定保留。
- 使用原本的 `client.chat(..., stream=True)` **原生串流**，逐段傳給瀏覽器。多輪 `messages` 應只有一筆原來的 `system`，接著是預算內近期的 `user`、`assistant`，最後是這次的 `user`；必要時加入舊歷史摘要（見第三節），不能重複多筆 system。
- 將 `OLLAMA_HOST` 放在 `app.py` 最上方，預設以來源程式實際設定為準（例如 `http://localhost:11434`）。網頁須可直接更換並驗證老師提供的 ngrok API **根網址**，依下節實作。不得在根網址後自行加 `/v1` 或 `/api/chat`。
- 本範例使用 Ollama 服務，不需要另加 API Key 表單。模型未下載、連線失敗或遠端 ngrok 無法使用時，要回傳清楚錯誤。

### Ollama 服務網址設定與連線驗證（必須實作）

- 在聊天首頁加入預設收合的「Ollama 連線設定」Accordion（原生 `<details>`／`<summary>` 即可），收合時仍顯示目前生效網址與最近一次連線狀態。展開後提供 Ollama API 根網址輸入框、原程式指定的模型名稱（唯讀）、目前生效網址、最近檢查時間，以及「測試連線」、「套用網址」、「恢復預設」按鈕。允許貼上老師提供的 `https://...ngrok-free.app` 等授權 ngrok 根網址，也保留原本本機 Ollama 的網址。**更換 ngrok URL 不必修改 Python、重啟 Flask、重新下載模型或清除聊天紀錄。**
- `app.py` 上方的 `OLLAMA_HOST` 是來源程式的初始預設，不再是唯一的連線設定。有效網址優先採用已成功套用的本機設定，沒有時使用原始預設。採簡單的 `ollama_settings.json`（專案根目錄、UTF-8、僅保存非機密的有效根網址，鎖定及原子替換）；Flask 重啟或頁面重新整理後應能恢復。損毀／不合法時回到安全的原始預設並顯示原因，不把舊的測試成功當成目前仍在線。該執行期設定檔加入 `.gitignore` 並排除交付 ZIP；不要保存 API Key、token 或完整敏感 URL。既有認證方式如有設定，仍由後端保管。
- 「測試連線」針對輸入框草稿網址實際呼叫 Ollama 的模型列表 API（優先使用既有 SDK 的 `Client.list()`，對應 `GET /api/tags`），驗證 HTTP／JSON 回應確為預期的 Ollama 模型列表，並確認原程式指定模型存在（依實際 Ollama 模型標籤語意比對，不能用模糊字串任意換模型）。依需要可用 `Client.show()` 確認該模型資訊。**HTTP 200、ngrok 網頁可開啟或健康檢查成功不等於模型可用，更不等於已完成真實串流推論。** 測試不送聊天歷史、不呼叫生成、不下載模型、不變更有效網址。
- 區分「尚未驗證」、「測試中」、「服務可連線且指定模型存在」、「服務可連線但指定模型不存在」、「網址不合法」、「DNS／TLS／連線逾時」、「ngrok 通道失效／回傳 HTML 警告頁」、「認證／權限失敗」、「HTTP／API 回應異常」等狀態；顯示安全、易懂的原因與檢查時間。連線驗證使用獨立可設定的短 timeout（例如 10 秒），**不更改原 Ollama 聊天推論 timeout、不限制模型生成時間**。無法驗證時首頁仍可用。不要以額度耗盡等未經確認原因替代真實錯誤；後端記錄階段、例外類型及安全診斷，前端不暴露 traceback 或機密。
- 「套用網址」必須對當前草稿做後端驗證（可重用與同一網址、模型及設定版本綁定的短期驗證結果，否則重新測試），僅在服務及指定模型驗證成功後才替換有效網址並保存；失敗保留原有效設定與草稿，不自動切換模型或其他服務。草稿修改立即使草稿驗證結果失效。恢復預設時回到原始 `OLLAMA_HOST`，重新檢查並如實顯示可用性；不刪除歷史。測試、套用、還原及展開設定本身都不能觸發模型生成。不要自動每隔數秒發送探測請求。
- **真正切換後端 Client，而不是只改 UI。** 每次 `/api/chat/stream` 接受本輪請求時，在鎖定下取得當前有效 host 的不可變快照，使用對應 `ollama.Client(host=...)` 與原本模型、timeout、system、options、keep_alive、think 及原生串流參數。若原程式使用全域 Client，更新其建立／取得方式以免永遠連向舊 host；可安全重用同一 host 的 Client。進行中的串流不得因網址變更而改連另一台服務；變更只影響下一輪。不把 host 欄位交給一般聊天 POST 任意覆寫，不把連線設定放入模型 messages 或 `history.json`。
- 建議新增最少量本地 API：`GET /api/ollama/settings`（讀預設、有效網址與最近檢查狀態）、`POST /api/ollama/test`（驗證 `{ "host": "..." }` 草稿）、`POST /api/ollama/settings`（驗證並套用）、`POST /api/ollama/reset`（恢復原始預設）。維持原聊天 API／NDJSON 契約。前端檢查 HTTP status 與 JSON 型別、處理逾時／失敗、避免重複提交與較晚回應覆蓋更新的草稿狀態；使用 `textContent` 呈現結果。所有設定寫入皆由後端驗證，不靠前端限制。
- **防止非同步競態**：草稿每次變更遞增 `draftVersion`（或等效 request sequence），測試、套用、還原回應必須與發出時的版本／網址相符才更新草稿驗證 UI；較晚回應不可覆蓋新輸入。後端套用使用設定 revision 或序列化提交，拒絕過期更新，避免 A/B 兩次套用反序完成而回寫舊 host。前端區分草稿與實際生效網址，必要時重新讀取後端有效設定；回應失效不代表後端提交可被忽略。測試 A 慢、B 快、草稿變更、重複提交及進行中生成，確認本輪所有模型請求皆固定原 host。

- **安全邊界：僅供 `127.0.0.1` 單人教學，Flask 不開放任意外部存取。** 驗證網址結構，只允許原程式明確配置且授權的本機／服務根網址，以及 HTTPS 的核准 ngrok 網域（以完整 hostname 或 DNS label 邊界匹配管理者明列的網域後綴；不靠字串包含判斷）。預設拒絕其他私有網段、metadata、任意 port、帳密、query、fragment、非根路徑及危險 scheme；允許去除末尾 `/`，不自行拼入 `/v1` 或 `/api/chat`。對外部 ngrok 目的地檢查 IPv4／IPv6、DNS rebinding 與實際連線目的地，禁止不受控 redirect／proxy，保留 TLS 憑證驗證；不能只依首次 DNS 檢查。若 SDK 無法滿足出口約束，使用受控 transport／出口政策或拒絕該目的地並明示限制。對設定與測試 API 驗證 Host／Origin、JSON 請求及同源操作，防止其他網站藉本機 Flask 發送探測或變更設定；不開放 CORS，不打造通用 HTTP proxy。已有的 Ollama 本機授權例外不得套用到 DDGS／Playwright 外部網頁擷取。
- README 與交付說明須讓學生直接操作：啟動 Flask → 展開「Ollama 連線設定」→ 貼上新的 ngrok URL → 測試連線 → 套用 → 繼續對話。遠端已有指定模型時，不要求本機 `ollama pull`。若 ngrok URL 到期，按相同流程替換即可；原先 `history.json` 仍可使用。
- **必測回歸**：以 Flask test client 搭配兩個 mock Ollama 端點 A、B（測試環境注入允許的 transport／host，不放寬正式安全政策），驗證原預設 A → 測試 B 不改設定 → 套用 B → 下一輪實際 SDK chat 呼叫 B → 恢復預設後回 A；指定模型不存在、HTML 假裝成功、逾時／離線、非法 URL、跨來源操作均有清楚狀態且失敗不污染有效設定；重新整理／重啟能還原有效 host、進行中串流固定原 host、歷史不遺失、純測試及設定操作的生成呼叫數為零。能連到老師提供的真實服務時才執行 Live 連線驗證，另區分模型列表成功與真實聊天串流成功。未提供可用服務不得宣稱 Live 通過。

## 三、history.json：真正能記住前面的對話

- 每個網站使用自己的 `history.json`，路徑固定在專案根目錄；以 UTF-8、`ensure_ascii=False` 儲存。**只有第一次完整成功回答後才新增檔案**，不預先加入虛構的聊天紀錄。
- 後端讀取並維護每輪歷史，依序儲存使用者問題及模型完整回答；刷新網頁或重啟 Flask 後仍能繼續多輪聊天；下次傳送問題時，應重新讀取已儲存歷史，依下方 Context 規範將近期訊息與必要的舊歷史摘要送入模型，而不是只在前端顯示舊訊息或無限制傳入全部歷史。瀏覽器不得自行傳入任意舊歷史，僅送交本輪問題。
- `Ollama` 送進模型的歷史角色為 `user` 與 `assistant`；只有必要的 `role`／`content` 內容參與模型請求，讓 `history.json` 可讀、可查。
- 若模型失敗、回覆空白、串流中斷、使用者中途離線，**不得保存那一輪的半成品**；完整成功後才一次寫入。使用簡單 `threading.Lock` 保護讀寫及「清除聊天」與對話的衝突，必要時用暫存檔 + 原子替換避免 JSON 被寫壞。
- 清除聊天必須清掉後端的 `history.json`（或寫成 `[]`），不能只是清畫面；目前對話仍在生成時應阻止或延後清除，避免互相覆寫。`.gitignore` 忽略 `history.json`、`conversation_memory.json`、`.env`、虛擬環境及快取。

### 長對話 Context 預算與增量記憶（必須實作）

**完整保存歷史不等於每次把全部歷史送進模型。** 保留 `history.json` 全部原始 user／assistant 訊息與既有 metadata，UI 仍能完整恢復；只調整送入模型的內容。以第一階段實際指定的模型、SDK、host 為準，不將其他專案的 `nemotron-3.5-bolt:e4b` 寫死。

- 在後端集中管理以下設定；64K 是參考教學 profile，不是所有 Ollama 模型／GPU 的保證。依原始 `options`、指定模型與可取得的 `Client.show()` 模型資訊及實際服務資源核對可用 Context。若原程式已明確設定較小容量、模型不支援或服務資源不足，保留相容的較小值並說明；無法確認時不宣稱 64K 已可用。不得為套用 profile 自動切換模型、下載模型或放大 GPU 配置。

| 設定 | 64K profile 起始值 | 用途 |
|---|---:|---|
| `NUM_CTX` | 65536 | 傳入實際 Ollama `options.num_ctx` |
| `NUM_PREDICT` | 8192 | 最大輸出 token 預算，傳入 `options.num_predict` |
| `CONTEXT_SAFETY_MARGIN` | 2048 | 模板、估算誤差等安全餘量 |
| `RECENT_HISTORY_MESSAGES` | 16 | 最近約 8 輪原始訊息，保留完整問答組 |
| `MAX_MEMORY_SUMMARY_UNITS` | 4096 | 長期記憶摘要預算（估算單位） |

- 上表僅調整 Context 與輸出預算；原始 temperature、top_p、top_k、seed、think、keep_alive 等行為不擅改。輸入預算 `num_ctx - num_predict - safety_margin`，64K profile 為 55,296。優先使用與實際模型及 chat template 相符的 token 計數；若無可用 tokenizer，以 UTF-8 bytes 加角色／模板開銷作保守估算，明示為 proxy 而非精確 token 數或絕對安全上界。可記錄 Ollama 回傳的 `prompt_eval_count`、`eval_count` 等可用資訊校對估算，缺值不造假。輸出上限不是牆鐘時間限制；不新增模型生成 timeout。
- 最終請求：唯一一筆原本 system（另以清楚分隔的非指令背景承載長期記憶摘要）、最近原始 `user`／`assistant` 完整問答組、本輪原始 user 問題；第二階段才加當輪檢索證據。舊歷史摘要不得覆寫 system instruction，不傳 sources、diagnostics 等 metadata；不將摘要偽裝成原始歷史或存回聊天。短對話若在預算內，不做額外摘要呼叫，維持原有一次串流生成。
- 超過近期窗口或輸入預算才整理較早已成功保存的對話，以相同模型及本輪固定 host 進行獨立非串流呼叫，只帶待摘要的歷史、已有且已驗證的記憶摘要及摘要任務指令，不帶本輪問題、原始檢索正文或整份無界 history。分批處理過長舊歷史，每次都檢查輸入／輸出預算；保留重要事實、使用者要求、未完成事項與必要的指涉，避免把模型推測當成事實。摘要為有損記憶，不保證逐字回憶。
- 使用可由歷史重建的本機 `conversation_memory.json` checkpoint：包含 schema／摘要版本、模型及必要設定識別、摘要、已涵蓋完整訊息組數與該歷史前綴 canonical role/content 的 SHA-256。只在前綴一致且設定相容時重用，增量處理新移出近期窗口的訊息；歷史被清除、修改、截短或 checkpoint 損毀即失效。Host 切換不清除原始歷史；摘要相容性無法確認時重建，不重用不可信 checkpoint。重啟／刷新不應無故重做摘要或呼叫模型。採 UTF-8、鎖定及同目錄暫存檔原子替換。
- 若摘要失敗或太長，記錄 `memory_summary`／`context_build` 的真實原因，保留原始歷史，改用預算內最近完整問答組，明示較早記憶暫未納入；不使用不相容舊摘要。若仍超限，優先移除最舊完整問答組並呈現記憶裁切；不可靜默截斷本輪問題或原 system。若必要內容單獨已超預算，回傳明確錯誤且不保存未完成輪次。各次摘要及最終串流均使用同一輪固定 host、模型和相容 Context 設定。
- 完整成功生成後先原子保存 `history.json`，再保存與該已提交歷史相容的 checkpoint（摘要不含尚未保存訊息）；checkpoint 寫入失敗只記錄警告，下輪驗證／重建，不使已成功保存的回答變成模型錯誤。歷史寫入失敗不得送 `done`，也不提交新 checkpoint；清除聊天時同步移除／失效 checkpoint，保留 Ollama 連線設定。`conversation_memory.json` 與暫存檔加入 `.gitignore`，排除 ZIP；搬移可信原始 history 即可重建，不要求學生手動執行摘要程式。
- 可將必要的 Context 診斷放在預設收合區（近期訊息數、摘要是否重用／更新／降級、估算預算與實際可知 token 計數）；只顯示真實狀態，不暴露 system、完整歷史、摘要內文、機密或 traceback。額外摘要呼叫會增加延遲與模型資源消耗，README 明示。

## 四、介面要大、簡單、真正串流

- 臺灣繁體中文、大字體，桌面聊天區寬約 `min(1200px, 94vw)`，訊息與輸入框字體至少 18px，標題 26–30px、按鈕至少 16px；手機自動縮排，不要出現橫向捲軸。
- 頁首是「Ollama 聊天室」，有清楚區分的使用者／AI 泡泡、`textarea` 輸入區、送出與清除聊天按鈕。`Enter` 送出、`Shift+Enter` 換行；送出時顯示「正在回答…」，避免重複送出。
- 畫面必須隨模型回傳的**真實文字片段**逐步更新，而非收到整篇回答後用計時器模擬；支援複製 AI 回覆。刷新頁面向後端取回歷史。
- 模型文字只能使用 DOM `textContent` 顯示，不能當作任意 HTML 執行；不要加入會載入第三方套件的 CDN。

## 五、Flask API 與前後端通訊

| 方法 | 路由 | 功能 |
| --- | --- | --- |
| GET | `/` | 聊天首頁 |
| GET | `/api/history` | 回傳後端 `history.json` 的對話 |
| POST | `/api/chat/stream` | 接收 `{"message":"問題"}` 並逐段回覆 |
| POST | `/api/clear` | 清除後端與前端歷史 |

- 串流用 **NDJSON**（每行一個 JSON）格式，請依序傳送 `{"type":"chunk","text":"..."}`，成功保存完整歷史後傳 `{"type":"done"}`；失敗傳 `{"type":"error","message":"易懂的原因"}`，不得寫入歷史。
- JavaScript 使用 `fetch()` + `ReadableStream` + `TextDecoder`，維護**跨 chunk 的逐行緩衝**，避免將半行 JSON 當完整訊息；只有收到 `done` 才算成功。串流中斷或沒有 `done` 時顯示錯誤並從後端重新載入歷史。
- 錯誤訊息不得顯示 API Key、環境變數、敏感內文或完整 traceback。後端以 request ID 與階段記錄 `connection_test`、`settings_write`、`history_read`、`memory_summary`、`context_build`、`model_stream`、`history_write`、`memory_checkpoint_write`、`ndjson_encode` 等實際錯誤類型及經敏感資訊遮蔽的 traceback；只有 Ollama 模型呼叫本身的錯誤才顯示模型失敗，不把摘要、檔案或序列化問題都稱為服務額度不足。歷史已提交但連線中斷時，以 `/api/history` 的真實結果為準，不重複提交。

## 六、Windows CMD：安裝一次，之後只用 `python app.py`

請把以下指令**原樣放進產出專案的 README，並在最後回覆中再顯示一次**；所有指令都在 Windows CMD 執行，不使用 Linux 指令，且不用 `python -m flask run`。第一次的 `pip` 安裝為必要前置步驟，並非每次啟動都要重做。

第一次在 Windows CMD 安裝套件（在解壓縮後的專案資料夾執行）：

```bat
cd ollama_flask
python -m pip install -r requirements.txt
python app.py
```

本機使用 Ollama 時，需先讓 Ollama 服務運作並備妥來源程式指定的模型；如果老師已提供 ngrok 遠端 Ollama，學生只需在網頁展開「Ollama 連線設定」，貼上根網址、測試連線並套用，不必修改 `app.py` 或在本機下載模型。下次開啟 CMD 並進入 `ollama_flask` 目錄後，**只要**：

```bat
python app.py
```

開啟 `http://127.0.0.1:5001`；按 `Ctrl+C` 停止。無法連線到 Ollama 或模型未下載時，Flask 仍應能啟動並顯示首頁，送出問題時提示清楚錯誤。

## 七、交付與檢查

- `requirements.txt` 只列實際需要的依賴；`README.md` 用簡單的 Windows CMD 指令，說明如何安裝、設定、啟動、測試、停止及排除錯誤。
- README 需包含：Windows CMD 安裝方式、確認 Ollama 服務已啟動、本機所需 `ollama pull` 指令（模型名稱從上傳程式讀取）、老師提供 ngrok API 根網址時如何在網頁測試、套用及恢復預設、`python app.py`、瀏覽 `http://127.0.0.1:5001`、以 Ctrl+C 結束，以及本機／遠端排錯。遠端已有模型時不要求學生在本機 pull。
- 在可以執行的環境中，檢查 Python 語法、Flask 路由與 HTML `fetch()` 路徑，並以模擬模型測試：兩輪上下文、成功後儲存、刷新恢復、清除、空回覆／失敗不儲存、NDJSON 正確斷行。
- 新增 `tests/test_context_manager.py`（可沿用已有測試位置），以實際 Context 組裝、暫存 history/checkpoint 及 mock SDK 驗證短對話只一次模型呼叫、超長歷史分批摘要、近期 16 則完整組、摘要重用及增量、前綴變更／損毀／清除失效、超長單輪、摘要失敗降級、各次呼叫固定 host、歷史寫入失敗無 done、checkpoint 寫入失敗不影響已提交回答、重啟後正常恢復。測試 64K profile 與較小 Context profile 的實際 SDK options／payload，並驗證較晚的 URL 測試回應不覆蓋新草稿。執行 `python -m unittest discover -s tests -p "test_*.py" -v`、`python -m py_compile app.py context_manager.py`、前端 JavaScript 語法檢查及 `python -m pip check`；列出實際 pass/fail/skip，不以靜態 grep 代替 runtime。README 說明 Context、完整歷史與摘要 checkpoint 的差別。
- 沒有可使用的真實 Ollama 模型服務時**不得假稱已實測真實模型**；請明列哪些為模擬測試、哪些未驗證。不要把 `.env`、金鑰、`history.json`、`ollama_settings.json`、`conversation_memory.json`、`.venv`、`__pycache__` 放進 ZIP。
- Python 原始碼以精簡、可讀、少依賴為原則。**每一行可執行的 Python 程式碼上方**都要用獨立的三個單引號註解區塊：先英文、後臺灣繁體中文，兩句簡明描述目的；註解區塊與上一段程式碼保持空行，不要為縮短行數寫複雜巢狀推導式。HTML／CSS／JavaScript 只需適量、真正有用的註解。

收到這兩份附件後，不需等待額外文字訊息或請使用者確認；請完成必要測試並輸出可下載的 `ollama_flask.zip`。

交付時，請在你的最後回覆明確列出：ZIP 下載連結、Windows CMD 的首次安裝／設定指令、`python app.py` 啟動指令與瀏覽網址、測試結果、Context profile 與摘要機制的實際限制，網頁更換 ngrok URL 與驗證連線的方法，以及**下一階段在同一對話提供 `Excel_BM25_檢索增強Prompt.md` 即可，`.xlsx` 為選用附件；沒有 Excel 時直接以 DDGS 為主，不要求補傳**，不必重新上傳本階段的 Python 單輪程式。
