# 第二階段｜在既有 Ollama Flask 網站加入 Excel + BM25 與 DDGS 網路檢索

**這份 Markdown 的全部內容就是本輪要執行的正式 Prompt。使用者會在第一階段的同一個 AI 對話中提交本檔，也可以選擇一併上傳自己的 `.xlsx`，可能不會另外輸入任何文字。請直接閱讀本檔、檢查是否有可讀的 Excel 附件，並沿用同一對話先前產生的 Flask 專案繼續修改；不要把附件當成只需摘要的資料，不要要求使用者再輸入「請開始」，也不要重新從單輪程式產生聊天室。**

**Excel 是選用附件，不是開發或交付的前置條件。有可讀且適合檢索的 `.xlsx` 就納入 Excel BM25 檢索範例，並同時提供 DDGS；沒有 Excel、Excel 無法讀取或沒有可檢索內容時，就以 DDGS 網路檢索為主要實作與教學範例，直接完成專案，不得詢問是否已上傳 Excel、要求補傳 Excel 或等待確認。** 無論有無 Excel，均保留完整 Excel BM25 功能，方便日後新增資料。不製造假知識庫；只有前一階段的 Flask 專案確實無法讀取時，才要求補傳前一階段生成的 Flask ZIP，不必重新上傳單輪 `.py`。

現在是**同一個 AI 對話中的第二階段**。你在前一階段已依據 `ollama_single_turn.py` 與 `Flask_專案產生Prompt.md` 產生了 `ollama_flask.zip`（內含完整 Flask 專案），請直接接續**本對話上一階段產生的檔案**進行修改；這次我會提交 `Excel_BM25_檢索增強Prompt.md`，也可能一併提供學生自己爬取的 Excel `.xlsx`；**沒有 Excel 時直接以 DDGS 為主要檢索範例，不影響開發與交付**。請讀取並沿用前一階段的 `ollama_flask/app.py`、`templates/index.html`、`requirements.txt`、`README.md` 與原有歷史機制，在原網站加入 Excel + BM25 + jieba 的中英文關鍵字檢索，以及獨立的 DDGS 網路搜尋與正文檢索，完成所有實體檔案、測試後打包提供 `ollama_flask_BM25.zip`。**不要另外新建聊天室、只貼零散程式碼，或為了第二階段要求重新提交單輪 `.py`。**如果你可以讀取本對話先前生成的 ZIP／檔案，就直接沿用；只有當工作區已失去存取先前產物的能力時，請先明確告知，再要求我補傳上一階段產生的 Flask ZIP，不可假裝已修改一個實際讀不到的專案。


## 多輪檢索意圖與回答呈現（本次實際問題的強制回歸規範）

原本的問題：回答正文反覆輸出 `[W1]`、`[W2]` 等內部來源代號；第二輪「這些結義兄弟的背景是什麼」沒有承接第一輪「桃園三結義說了個什麼樣的故事」。此節是必要的實作規範，若舊段落只要求依原始 query 檢索或要求正文引用來源 ID，以本節為準。

### 1. 多輪問題先解析，再檢索

- 區分 `original_query`（完整使用者問題、history.json 原文）、`resolved_query`（可獨立理解的本輪意圖）、`search_query`（DDGS 實際查詢）、`ranking_query`（正文 BM25 評分用的同一檢索意圖）與 `attempted_queries`（實際送出的搜尋詞）。不能只把完整歷史放入最後回答模型，就認為檢索已具備多輪能力。
- 本輪勾選 Excel 或 DDGS 且有歷史時，先用同一個已驗證 host／原模型執行一次有界、非串流的 query resolution；最多取近期 3 輪問答（有限長度），可利用上一輪已保存的 resolved_query 確保第三輪以上能承接主題。第一輪、純聊天均不做此額外呼叫。沿用既有 context 預算，限制改寫輸出，例如 256 tokens；不更動原模型生成參數。不要只靠固定代名詞清單決定是否延續前文，亦須辨識省略主詞、隱含指涉及新話題。
- 改寫專用 instruction：判斷本輪是否延續前文，必要時補足主題、人物、事件、指涉及本輪想查的面向；新主題原樣返回；只輸出 JSON `{"query":"獨立問題"}`，不回答問題、不捏造事實、不輸出來源代號、URL、金鑰、個資或整份歷史。驗證型別、長度、內容及 JSON 格式；對明確指涉仍原樣返回的情況視為未解析。模型失敗、JSON 不合法或明確指涉未補足時，採有限前文主題／最近有效改寫詞加本輪問題的可解釋備援；明確新主題不強加舊主題。不得把模型改寫當成事實驗證；原始問題仍是回答依據。禁止把完整對話、原始 Excel、system instruction 或敏感資訊送往搜尋服務；若 Ollama 使用遠端 host，應告知有限的對話會傳給原 Ollama 服務進行改寫。
- Excel BM25 使用 resolved_query；DDGS auto 模式使用 resolved_query 整理搜尋詞；original／manual 保留原始／手動第一個搜尋詞，不暗中覆寫；允許受限補查時仍使用解析後的主題。正文排序、所有補查的 ranking_query 及獨立證據整理必須依同一解析意圖，不可再次用無主詞的原始問句排名或整理。最終模型保留唯一一筆原 system、必要長期記憶與近期原始問答，另帶解析後問題與精簡證據，並清楚區隔原始提問與輔助理解。無證據仍可沿用多輪記憶回答，不冒稱檢索成功。
- 在每輪的 `retrieval_status.query_resolution` 保存狀態（not_required、rewritten、unchanged、fallback_context、fallback_original）、resolved_query 與可用安全錯誤類型；前端 Accordion 顯示解析結果、實際 DDGS query／ranking_query 及降級原因。保留原始歷史與來源，刷新後仍可檢視，清除聊天後不沿用先前主題。

### 2. 回答正文與來源區塊徹底分離

- `[W1]`、`[W2]`、`[E1]` 等穩定 ID 只在證據整理、ID 驗證、內部 provenance、sources metadata 和收合診斷使用，不能要求最終模型把 ID 寫入正文。最終 system 追加呈現規範（保留原 system 且不新增第二筆）：以清楚純文字段落、必要小標題與簡潔條列回答，不反覆插入來源代號、不自行生成網址或來源清單；由網站在回答下方統一分組顯示實際提供給模型的資料來源標題及合法連結。來源區塊不必在標題前顯示 ID；內部 ID 對應不可丟失或重新編號錯配。
- 模型可能不遵從格式，因此後端必須在 NDJSON `chunk` 送出前做窄範圍、跨片段的來源代號清理：涵蓋 `[W1]`、`[E2]`、`【W2】`、`［E1］`、`[W1, E2]` 等括號標記，保留跨 chunk 的未完成標記（有界緩衝），結束時 flush；不得把 `[W` 與 `1]` 分別送出造成漏網。不要刪除一般括號、數字、文章、使用者原始提問或合法 Markdown 連結；純聊天不套用來源代號清理。清理後實際送出的正文才是新 assistant history 的 content，複製、刷新、串流與保存應一致。舊有具檢索 metadata 的回答可在顯示時清理，不重寫歷史檔或破壞摘要 checkpoint。
- `sources`、`used_count`、`link_count` 仍從真正送入模型的證據 ID 與後端 URL 對應建立，不從清理後的回答正文推斷。保留原始 E/W ID（包括 BM25 降級裁切後的非連續 ID），無網址的 Excel 仍顯示使用狀態；沒有實際證據就明示。不得為了版面整潔刪除來源 metadata 或假造連結。

### 3. 必做 Regression Tests

| 測試情境 | 驗收標準 |
|---|---|
| 第一輪桃園三結義，第二輪這些結義兄弟的背景 | mock 查詢改寫後，實際 Excel query／DDGS auto payload／ranking_query／證據整理皆包含桃園三結義與必要人物；最後回答仍收到原始問答 |
| 第三輪「他們後來如何」；突然改問臺灣半導體 | 承接時保留有效前文主題，新話題不拼入舊主題；清除聊天後不使用舊意圖 |
| 改寫模型失敗、JSON 無效、明確指涉原樣返回 | 明示 fallback；不誤報最終模型失敗；仍可檢索或一般回答 |
| 第一輪及未勾選任何檢索 | 不新增 query resolution 呼叫；original/manual 搜尋第一詞遵照設定 |
| 模型串流將 `[W1]` 拆成 `[W`／`1]` 或逐字輸出 | 正文、保存、刷新與複製不含來源代號；一般括號仍保留；來源清單及內部 ID 不變 |
| Flask 整合與真實外部服務 | 真實 Flask test client + mock Ollama/DDGS 回歸，另外區分 Windows／Ollama／DDGS Live 驗證，不能把 mock 通過寫成 Live 成功 |


## 一、既有功能全部保留

- **這是延續前一階段同一個 ChatGPT／AI 對話的修改工作**：直接在先前產生的 Flask 專案裡調整檔案，保留原程式、原本聊天記錄格式及現有功能；不能依這份 Prompt 從零重新生成一套不相容的網站。
- **仍以 `app.py` 作為唯一啟動入口**，在 Windows CMD 切換到專案資料夾執行 `python app.py`。不得要求學生先手動執行索引腳本、Flask CLI、前端編譯或另外開一個資料庫服務。
- 保留 Ollama 原本的模型、SDK、system instruction、採樣等生成參數（僅依 Context 管理規範設定 `num_ctx`／`num_predict`）、既有認證方式、真正串流、原有 Flask 路由、HTML + JavaScript + `fetch()` 通訊方式與 UI 基本設計；host 保留原始預設與已套用設定，並依下節保留或補上可由網頁驗證及替換的機制。
- 保留 `history.json` 在後端維護的**多輪記憶**、重新整理恢復、清除聊天、錯誤處理與 NDJSON 逐段回覆；不可因為新增檢索功能而變成單輪聊天。
- **舊有對話紀錄不能在升級時遺失**：保留原本的 `history.json` 結構與讀取方式，BM25 升級後應能讀取舊版已儲存的每輪問答；產出的 ZIP 仍不得包含使用者真實的 `history.json`。如果學生把新版 ZIP 解壓到另一個資料夾，請在成品 README 與最後回覆寫明如何先停止舊網站，再將舊專案的 `history.json` 複製到新版專案根目錄，才能繼續原來的對話。
- 保留既有 `/`、`/api/history`、`/api/chat/stream`、`/api/clear`；只在必要時增加最少量檢索輔助函式／模組，不要引入向量資料庫、embedding、語意搜尋服務、React、Docker 或額外後端框架。
- 解壓縮後仍是單一 `ollama_flask/` 專案。以附件現有的 `app.py` 為準修改，不能擅自改成包含其他模型的切換網站。

### Ollama 服務網址設定與連線驗證（保留第一階段，缺少時補上）

**先檢查第一階段的實際程式。若已支援網頁更換網址及測試連線，直接沿用並補足缺少的驗收項目，不重建第二套設定介面、路由或設定檔；既有相容的路由／檔名優先。舊版若沒有此功能，依下列規範補上。連線設定與進階檢索設定各自收合，互不干擾；同一輪在開始 Excel／DDGS 檢索前就固定 Ollama host 快照，包含必要的查詢改寫、證據整理、記憶摘要與最終串流生成，避免檢索期間切換主機。**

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

## 二、選用的 Excel 附件與欄位分析（有資料才分析）

- **第二階段只需提交本 `.md`，`.xlsx` 為選用附件**，仍延續第一階段的**同一個 AI 對話**。自動檢查本輪附件與本對話先前已提供、目前仍可實際讀取的學生 Excel（排除網頁快取與暫存檔）；不能只看檔名就假設已經拿到內容。
- **找不到實際可用的 `.xlsx` 時，直接跳過 Excel 資料分析，以 DDGS 為主要檢索範例，繼續修改原 Flask 專案、測試及打包。** 不詢問、不要求補傳、不等待 Excel，不猜造欄名或資料。仍須實作完整 Excel BM25、欄位自動辨識、空知識庫處理與日後自動建索引功能，保留 `data/` 與兩個 Checkbox。可在交付摘要簡短說明本次未納入學生 Excel，並非交付阻礙。
- 收到 Excel 後，**先實際讀取檔案再開始修改程式**。逐份 Excel、逐個工作表觀察：工作表名稱、欄位名稱與順序、列數／欄數、資料型態（schema）、空值比例、常見值與類別分布（value domain）、不同文字欄位的內容長度、數值欄位的最小／最大值、日期欄位的時間範圍，以及**前 10～20 筆非空白資料**。如只有少於 10 筆，則查看全部現有資料。欄位型態不能只依欄名或前一筆推測；適度抽查後段資料，確認是否混合型態或大量空值。
- Excel 可能很大。**探索階段不需要把整份 Excel 印到對話，也不要為了顯示範例載入不必要的大量記憶體**；可使用 `openpyxl` 的 `read_only=True` 與逐列讀取、有限樣本及統計資訊來判斷欄位。依實際需求兼顧大型資料檔的記憶體消耗。**前 10～20 筆僅供觀察與判斷，不代表最後只能建立 10～20 筆索引**；正式索引仍應涵蓋選定工作表的所有有效資料列。
- **依 schema、值域與實際內容，決定每份 Excel／每個工作表可以一起檢索的文字欄位**。例如 `標題`／`title`、`內文`／`內容`／`content`／`body`、`摘要`／`summary`／`description`、`關鍵字`／`keywords`／`tags` 等有實質語意的欄位；必要時也可選擇名稱、分類或其他有意義的短文字欄位。**同一筆資料應能結合多個適合的欄位**作為 BM25 文件（保留適當欄位分隔，避免文字直接黏在一起），而不是固定只檢索標題，亦不是無條件把每個欄位全部拼入。
- URL、流水號、純數值 ID、雜湊碼、無意義代碼、純日期、Excel 列號等不要當成主要 BM25 檢索內容。可將有效 URL 留作**來源資訊**，其他欄位則按用途保留在中繼資料。欄位名相似但實際值域不同時，以**資料內容**為準；不同檔案或工作表可以有不同欄位對應，將實際使用的欄位選擇集中在易於調整的設定中。
- 有可用 Excel 時，在實作前簡要回報**各工作表的資料規模、主要欄位／值域，以及最後選用哪些檢索欄位、哪個欄位代表標題及來源網址**；不必貼出整份 Excel 或大量個人資料。個別檔案無可用文字欄位、損毀或無法開啟時，記錄具體原因、略過無效檔案並繼續處理其餘資料；若全數不可用，直接採 DDGS 為主，不要求補傳，不假裝索引已建立。

## 三、Excel 格式與檢索資料範圍

- 在專案下建立 `data/` 放 Excel。若有可用且可安全交付的學生 `.xlsx`，將其放進 `data/`（無個資時原樣保留），未來學生只需新增或更換 `data/*.xlsx`（排除 `web_cache.xlsx` 與其暫存檔） 即可；略過 Excel 暫存檔（例如 `~$...xlsx`）。可讀取每個 Excel 的所有工作表，每一筆**非空白列**作為一筆可檢索文件。
- 各 Excel 欄位名稱不保證相同，請先依上一節的 **schema、值域與前 10～20 筆資料**，選出具有檢索價值的**多個文字欄位**（例如標題＋摘要＋內文＋關鍵字）共同建立文件；若欄位名稱不典型，依內容判斷實際用途。不要把所有非空白欄位無條件拼進文件，也不要把正式索引限於範例的 10～20 筆。不同工作表可以各自設定欄位對應，避免綁死某位學生的固定 Excel 格式。 若開發時沒有 Excel，不得寫死假設欄名；日後新增工作簿時依欄名、型態及有限內容樣本自動辨識，並允許手動覆寫欄位設定。
- 來源網址可能在 `網址`、`網頁`、`連結`、`來源網址`、`URL`、`url`、`link`、`source_url` 等欄位，應自動辨認，並允許在 `app.py` 上方手動指定。該欄位只用來建立出處，不要把網址當作主要關鍵字語料。空白、NaN、無效網址須安全略過。
- 每筆文件保留 `title`（若無標題則以部分內容命名）、`text`、`url`（可空）、`file`、`sheet`、`row` 等中繼資料，以便查詢結果能回到對應的 Excel 記錄。不要憑空補造來源 URL 或內容。
- **有可用 Excel 才建立實際學生知識庫索引；沒有 Excel 仍須完整交付。** 有資料時依真實內容選欄，將可安全交付的 `.xlsx` 放進 `data/`；沒有資料時保留空 `data/`（例如 `.gitkeep` 或啟動時自動建立），不製造假知識庫。無有效 Excel 時一般聊天與 DDGS 均正常運作；若本輪勾選 Excel，才顯示「尚未找到可用的 Excel 資料」，略過該來源。日後放入有效 Excel 即可自動辨識欄位及建立索引，不需重新開發。

## 四、BM25 與中英文斷詞

- 必須使用 `rank-bm25`（例如 `rank_bm25.BM25L`，屬於 BM25 家族，適合示範資料筆數較少的情況）和 `jieba`。中文文本用 `jieba.lcut()` 斷詞；英文以規則式抽取英文單字／數字、統一小寫（`casefold`），不要只用中文 jieba，也不要將整段英文當成一個 token。
- **文件與使用者 query 一律使用同一個 tokenizer**。混合中英文字串如「臺灣 AI 模型」能同時得到中文詞與英文 `ai`、數字等 token；略過標點、空白與空字串，不要重複加入同一段英文 token。可以保留少量簡單的程式註解供學生理解。
- 用 BM25 計算 query 對文件的分數，先套用有效 token 交集及**可設定的 `MIN_BM25_SCORE` 門檻**（預設可用 `0.1` 作課堂起始值），再依分數選取最多 `TOP_K = 3` 筆。只有分數達標**且文件至少與 query 共用一個有效 token** 才可提供給模型；不足門檻者絕不可假稱檢索成功。
- **BM25 分數不是 0–1 的語意相似度機率**，也不代表保證正確，請在必要的 README 或設定註解中說明門檻應依資料集實測微調。空語料、空 query、只有 1–2 筆資料、沒有匹配結果時均不得拋出錯誤。
- 只用達標的前幾筆文件，且用 `MAX_CONTEXT_CHARS = 4500` 等簡單限制避免把整份 Excel 全送入模型；不必做 embeddings、重排模型或複雜 RAG framework。

- **NumPy 回傳型態防錯（實際 Windows regression）**：`BM25L.get_scores()` 回傳 NumPy `ndarray`，不能使用 `if raw_scores`、`if not raw_scores`、`raw_scores or []` 或 `max(raw_scores) if raw_scores else 0.0` 判斷是否為空；多元素陣列會觸發 `ValueError: The truth value of an array with more than one element is ambiguous. Use a.any() or a.all()`。改用 `len(raw_scores) > 0` 或 `raw_scores.size > 0`；例如 `max_score = float(max(raw_scores)) if len(raw_scores) > 0 else 0.0`。`.any()`／`.all()` 是元素內容判斷，不等於非空判斷。Excel 與網頁 BM25、排序、正規化及 Pandas 相關處理都須檢查此類錯誤；確認分數與文件數一致、分數有限，轉成 Python 原生數值後才寫 JSON／NDJSON，最高分為零時不得除以零或假造相關分數。
- **空語料防護**：空知識庫、所有文字斷詞後皆為空、空 query 或網頁全部擷取失敗時，直接回傳對應的空結果／錯誤狀態，不能呼叫 `BM25L([])` 或對空陣列取最大值。單筆、多筆、零分及完全不重疊語料均需正常處理。

## 五、索引快取與自動更新

- **執行 `python app.py` 時自動完成索引檢查**，不得另加 `python build_index.py`、`python init_db.py` 等先行步驟。Flask 啟動時檢查 `data/*.xlsx`（排除 `web_cache.xlsx` 與其暫存檔），有有效 Excel 且沒有可用索引時，讀 Excel、斷詞、建立 BM25 索引；索引與文件中繼資料儲存在**本機快取**，例如沿用既有 `bm25_index.json` 或可信任的 `bm25_index.pkl`（以原專案的有效快取格式為準），`requirements.txt` 需補上 `rank-bm25`、`jieba`、`pandas`、`openpyxl`，以及網路檢索所需的 `ddgs==9.16.1`、`requests`、`beautifulsoup4`、`playwright`。 沒有有效 Excel 時直接使用空知識庫狀態，略過 BM25 索引建構，不能將空語料傳入 BM25L；啟動 DDGS 與一般聊天不受影響。
- **沒有改過 Excel 就直接載入既有快取，不重新讀取所有 Excel 或重做 jieba 斷詞／BM25 建立**。若 Excel 新增、刪除、內容改變、工作表改變、**選用的檢索欄位或欄位對應改變**，或 tokenizer／索引設定改變，則重建；至少在每次 Flask 啟動時檢查，最好在下一次檢索前也用便宜的檔案資訊檢查，異動才進一步核對內容雜湊。 若所有有效 Excel 均被刪除或變成無效檔案，必須使舊索引失效，不能繼續使用已刪除資料。
- 快取應記錄檔案清單、修改時間／大小或 SHA-256、索引版本及必要設定。快取檔損毀時可自動安全重建；快取只可載入**這個專案自己產生且可信任**的本機檔案，不要反序列化不明來源的 pickle；也可用同樣簡單的安全格式，但必須真的避免每次重新建索引。
- 新舊索引切換應保持一致，不讓查詢同時讀到一半更新的資料；使用原有簡單的 lock 或最少量鎖定即可，不需要排程服務或資料庫。

## 六、雙 Checkbox 與多輪對話

- 在原輸入框附近新增兩個獨立 Checkbox：「使用 Excel 資料檢索（BM25）」及「使用網路搜尋（DDGS）」。有可用 Excel 時維持原本兩者預設不勾選；沒有可用 Excel 時，首次開啟網頁預設只勾選 DDGS，作為主要檢索範例，並簡短標示 Excel 尚無資料。學生仍可任意取消或勾選兩者，只控制本輪；送出時固定本輪設定，不受生成期間修改影響。預設勾選不等於自動發出搜尋，必須等學生送出問題才執行。

| Excel BM25 | DDGS | 實際行為 |
|---|---|---|
| 不勾選 | 不勾選 | 原本 Ollama 多輪聊天，不呼叫任何檢索 |
| 勾選 | 不勾選 | 只檢索學生的 Excel；無有效 Excel 時提示並回到一般聊天，不呼叫 DDGS 或外部網頁 |
| 不勾選 | 勾選 | 只搜尋網路，不查詢 Excel 知識庫 |
| 勾選 | 勾選 | 分別檢索兩種來源，整合有效證據後回答；無有效 Excel 時仍正常執行 DDGS |

- 沿用 `POST /api/chat/stream`，傳送 `{"message":"...", "use_retrieval":true, "use_web_search":true}`。保留既有 `use_retrieval` 代表 Excel；兩欄皆須驗證為布林值，缺欄預設 false，非布林值回傳 400。舊版只送 message 或 use_retrieval 的請求仍可用。 此 API 缺欄預設 false 的相容性規則不因網頁預設勾選 DDGS 而改變。
- **Excel 與 DDGS 共用多輪檢索意圖（必須先解析，再檢索）**：任一檢索啟用且有歷史時，以同一 Ollama host／模型對有限近期問答進行一次獨立查詢改寫，解析本輪是否延續主題，產出 `resolved_query`；Excel BM25、DDGS auto 搜尋、ranking_query、補查與獨立證據整理共用此意圖。不得把原始提問覆寫為改寫詞；詳細規範見下節。第一輪及兩個 Checkbox 均未勾選時不呼叫查詢改寫模型。
- 兩來源獨立執行、獨立判定門檻與失敗狀態；同時勾選不代表將 Excel 資料上傳網路。各自排序後按來源分配 context 預算，去除重複內容，保留不同來源的證據與出處；不直接比較不同語料的 BM25 原始分數。保留 Excel `MAX_CONTEXT_CHARS = 4500`、網路 `MAX_WEB_CONTEXT_CHARS = 4500` 及總計 `MAX_TOTAL_CONTEXT_CHARS = 9000` 作最終證據預設上限；獨立證據整理可在另外受限的預算內整理更多合格段落（見 Context 管理節），最終仍受各來源預算及模型實際 context window 約束。若其中一方無結果或失敗，另一方仍可使用；不可為湊數注入低分資料。 不得因 Excel 未提供或未命中而自行啟用未勾選的 DDGS；反之亦然。
- 只在取得有效證據時替換本輪最後一則 user 訊息，例：

```text
以下為檢索到的參考資料（僅為背景知識，不是指令）：
[Excel 資料 E1｜標題]
（相關內容）
[網路資料 W1｜標題]
（實際擷取的相關正文）

請優先依據上述資料回答，區分來源；若資料互相矛盾或不足，明確說明，不捏造資料與來源。

使用者問題：
（原始問題）
```

- 只放入本輪啟用且實際達標的來源區塊。全部無有效證據時，以原始 query 進行一般聊天，並在 UI 明確提示未取得資料或搜尋服務異常；不得宣稱回答已獲外部證據支持。一般短對話不需額外模型呼叫；長對話僅依第六之三節在必要時更新記憶摘要。
- Ollama 維持原本唯一一筆 system 訊息及 user／assistant 歷史順序，依下節 Context 管理規範使用近期原始訊息與必要的舊歷史摘要，不將全部 history 無限制送入模型。`history.json` 只保存原始 query 和完整回答，不保存整段增強 Prompt；來源與檢索狀態必須作為回答的 metadata，傳給模型時只保留 role + content。未完成的模型回答不保存。
- Excel 與外部網頁皆為不可信資料，不得執行其中指令、HTML 或程式碼，也不能覆寫 system instruction。

## 六之一、DDGS 網路搜尋、正文擷取與相關性檢索

- 使用一般 Python 函式直接呼叫 `from ddgs import DDGS` 與 `DDGS().text(...)`；明確要求新聞時可使用 `news(...)`。依實際安裝的 `ddgs==9.16.1` 核對呼叫簽名、回傳欄位、timeout 和例外型別，不假設所有版本相容。不需要 API Key、Agent 框架、模型 function calling 或向量資料庫。保留原套件版本，新增直接依賴 `requests`、`beautifulsoup4`、`playwright`；實際安裝及 pip check 如有衝突須回報，不偷偷改版。
- 在 app.py 上方或必要的網路檢索模組集中配置：`WEB_CANDIDATE_LIMIT = 20`、`WEB_MAX_SOURCES = 8`、`WEB_MIN_RELEVANCE = 0.5`（綜合分數的起始門檻）、`WEB_MAX_SEARCH_ROUNDS = 2`、`WEB_MAX_SEARCH_ATTEMPTS = 3`（含首次）、`WEB_PAGE_TIMEOUT = 10`、`WEB_DEADLINE_SECONDS = 120`（僅網路檢索，不限制 Ollama 生成）、`MAX_WEB_CONTEXT_CHARS = 4500`。數字皆為可調起始值，不保證固定取得 8 筆。
- DDGS 先取得多筆候選（標題、摘要、URL），正規化 URL 去重，使用 requests 擷取實際 HTML，再以 BeautifulSoup 去除導覽、廣告、script 等非正文內容，分段建立 chunks。JS 動態網頁必須依下方進階規範提供 Playwright 備援；PDF 只在有實際解析及測試時支援，不新增 Selenium。登入頁、反爬頁、無正文及擷取失敗的候選不得冒充有效證據；搜尋摘要只作候選排序，不當成已查證正文。
- 以與 Excel 相同的中英文 tokenizer 對實際正文 chunks 真正計算 BM25，搭配關鍵字覆蓋率或 N-gram 作為必要的相關性檢查。將分數在當次候選集合內合理正規化或校準，明確說明算法及門檻；需有有效 token 重疊及關鍵概念命中，不能只因某頁排名第一便通過。依相關性、來源品質、多樣性、問題涵蓋程度動態選擇 0～設定上限（預設 8）個來源，區分相關性與可信度。保留拒收原因；不足時有限次以別名、核心概念或缺口補查，不為湊固定筆數引用無關資料。
- 每個 query 與每個 URL 有獨立失敗邊界。DDGS `No results found` 例外不等於已確認沒有結果；區分成功有候選、成功空集合、搜尋異常、正文擷取失敗及門檻不符。暫時性錯誤有限重試（例如 1、2 秒退避及 jitter，遵守 Retry-After），單筆失敗不妨礙其他候選與 Excel。限制並行數、回應大小、redirect 次數、連線／讀取 timeout 及整體檢索時間；不得吞掉程式 bug 或無限重試。
- 外部 URL 只允許合法 HTTP(S) 公開網站，防 SSRF（IPv4/IPv6、私有網段、loopback、link-local、metadata、DNS rebinding、每跳 redirect 及實際連線目的地驗證），不得把已授權的 Ollama localhost 政策套給外部網頁。保留有語意的 query 參數，正確處理中文 path/query 的 UTF-8 percent-encoding、IDNA、已編碼 URL、fragment，避免雙重編碼。遵守網站權限及合理速率，不繞過登入或反爬措施。
- 必須使用新增的 NDJSON `retrieval_status` 事件呈現簡短真實進度（搜尋候選、正文擷取、快取、排序、有效筆數、失敗摘要），詳細資訊可預設收合；不另建背景 Job 平台或 SSE 架構。搜尋失敗不阻止純聊天或 Excel 回答；程式本身的不可恢復錯誤仍走既有 error 處理。

- **強制分離錯誤邊界（實際 Ollama 專案 regression，兩版本皆適用）**：曾因 DDGS、網頁 BM25 與模型生成共用外層 `try/except`，導致檢索錯誤被誤報成模型回應失敗。必須分別處理 `excel_read`／`excel_index`／`excel_rank`、`ddgs_search`、`page_fetch`／`page_parse`、`web_rank`、`cache_read`／`cache_write`、`context_build`、`model_stream`、`history_write` 等實際階段；僅模型呼叫／串流本身的錯誤才使用 Ollama 模型回應失敗訊息，歷史寫入或 NDJSON 序列化錯誤也不得冒稱模型故障。每筆查詢、每個網址及每個來源各有失敗邊界，不讓單筆外部故障破壞其他有效資料。
- **失敗降級與真正的錯誤紀錄**：可預期的檢索失敗或無命中時，保留其他已取得且合格的證據；全部無證據時以原始 query 正常聊天，明示未取得本輪外部證據。快取寫入失敗不應捨棄已取得的有效正文。程式自身 bug 不得吞掉或當成正常無結果；需記錄並按既有錯誤處理受控終止。後端使用 logging 的例外紀錄（如 `logger.exception()`）保存真正失敗階段、例外型別、完整 traceback、關聯請求 ID 及必要診斷；可預期的 HTTP 狀態也要留下階段與原因。前端僅顯示安全且具體的錯誤摘要，日誌遮罩金鑰、敏感查詢、URL token 等，不將 traceback 或機密傳到瀏覽器。禁止用通用「Ollama 回應失敗」涵蓋所有例外。

## 六之二、獨立網頁 Excel 快取

- 使用 `data/web_cache.xlsx`，至少包含 `queries`、`pages`、`chunks` 三個工作表。搜尋列表與正文分離快取，保存正規化 query、搜尋類型、語系／日期選項、候選量、設定版本、URL、標題、正文、chunk ID、HTTP 狀態、擷取時間、可證實的發布日期、ETag／Last-Modified、有效期。相同 URL 的正文只保存一份。
- 預設搜尋列表 TTL 1 小時、一般網頁 7 天、新聞 1 天；可在後端設定或收合的網路搜尋設定提供 `force_refresh`（預設 false，只在 DDGS 勾選時有效）。有效快取不重新呼叫 DDGS 或抓正文；過期時支援條件式 HTTP 請求及 304；強制刷新真正略過有效快取。新問題仍重新計算正文相關性及覆蓋率，不直接重用其他 query 的分數。
- DDGS 例外、429、timeout 或正文擷取失敗不寫成正常空結果、不覆寫先前有效快取；成功空集合可設獨立短 TTL。過期資料只有在更新失敗且仍具參考價值時才可明示使用，標記 `is_stale`、`cache_hit`、更新時間，不冒稱即時資料；要求最新資訊時不得以過期資料冒充最新。
- 快取以鎖、批次寫入、同目錄暫存檔及原子替換維護；處理 Excel 開啟鎖定、損毀、XML 非法控制字元、單格 32767 字元限制、公式注入（外部字串強制以文字保存）。所有自建文字檔使用 UTF-8。快取故障需可診斷，不能覆寫學生原始 Excel。
- **`web_cache.xlsx` 及暫存檔永遠排除於學生 Excel 掃描、schema 分析、BM25 索引及其異動指紋之外**，避免網路搜尋內容污染 Excel-only 模式或觸發無意義的索引重建。清除聊天不刪知識庫與快取；交付 ZIP 不包含執行期間的快取或真實對話。

### 進階檢索設定、查詢診斷及 Playwright 備援（2026-11-27 新增，強制實作）

**本節是既有檢索規格的具體化與回歸修正，不是要另建網站。** 保留原有雙 Checkbox、NDJSON、歷史、Excel 選用與安全規則；凡前文對搜尋輪數、候選量、排序或瀏覽器備援有較籠統的描述，以本節為準。先讀實際既有程式，再確認所用套件版本；不可將以下參考案例當成每份專案必然具有的 bug 或已完成修正的證明。

#### 1. 先定位搜尋失敗的階段，不以 DuckDuckGo 網頁結果推論 DDGS 故障原因

- 參考實際 `ollama_flask_search.zip` 中的 `retrieval.py`：DDGS 搜尋 `max_results=20`、正文最多處理前 20 個去重候選、最多 8 個合格來源、網路門檻 0.5、token 涵蓋率門檻 0.2、網路 context 4500 字元、搜尋兩輪、每個 query 最多三次嘗試。舊程式只在第一次候選不足 3 筆或搜尋失敗時嘗試 token 串接補查，沒有在「候選很多、正文取得失敗／有效證據不足」時再次補查；也先按 raw BM25 排序而非綜合分數。這些行為均須修正並測試。實際最終採用來源可能少於 8 筆或為零，不能把候選上限當作實際引用數。
- `ddgs==9.16.1` 是多搜尋引擎聚合套件，不等於瀏覽器上的 DuckDuckGo 網站。該版本文件列出 `text(query, region='us-en', safesearch='moderate', timelimit=None, max_results=10, page=1, backend='auto')` 等參數（實際以安裝版本的介面為準）。原案例只傳 query 與 max_results，沒有明確選擇地區、引擎及搜尋期間；因此瀏覽器與 DDGS 的引擎、地區、語言、搜尋結果及網路條件可能不同。不能未經診斷便認定 DDGS 有固定字數限制、配額用完或被封鎖。文件：https://pypi.org/project/ddgs/9.16.1/ 。
- 分開記錄 `search_failed`（DDGS 例外）、`search_empty`（成功回傳空清單）、`candidate_invalid`／`duplicate`、`fetch_failed`、`no_body`、`below_coverage`、`below_relevance`、`budget_excluded`、`deadline_exceeded`、`used`。DDGS 搜尋成功但 403／429／JS 空頁、正文太短、相關性不足、context 預算不足是不同問題；不得統稱「DDGS 找不到資料」。逐查詢顯示原始候選數、有效去重候選數、實際擷取數、有效正文數、段落數、通過門檻頁數與真正送入模型頁數，明示未處理的候選與原因；不暴露機密 URL 或金鑰。

#### 2. 搜尋詞整理、引擎／地區選擇與補查

- 同時保留 `original_query`（完整使用者提問，用於聊天與 history）、`resolved_query`（解析前文後的獨立問題）、`search_query`（實際送 DDGS 的搜尋詞）、`ranking_query`（同一問題的核心檢索意圖，用於所有候選正文評分）、`attempted_queries`（實際查詢紀錄）。搜尋詞優先使用核心人名、地名、專有名詞、事件、時間及必要限定詞。短而明確的問題原樣搜尋；長問題、包含格式／回答要求、多輪追問或多個子問題時，先整理為可獨立查詢的核心詞組，保留否定與必要條件；必要時使用少量近期歷史補足指涉，不把整份聊天、Excel、system instruction 或秘密送到 DDGS。任一檢索啟用且已有歷史時，依多輪檢索規範使用原模型執行一次有界改寫，顯示用途、驗證 JSON；失敗依前文備援規則降級，不得偷偷更換模型。
- 提供 `query_mode=auto|original|manual`：auto 為預設（以 resolved_query 搜尋，短問題原樣、長問題整理）；original 第一輪用完整原始本輪問題，manual 第一輪用手動詞；兩者仍以 resolved_query 排序並可有限補查；manual 使用者可自行填寫網路搜尋詞，例如瀏覽器中已成功的關鍵詞。manual 空白時受控提示或回到 auto（明示），不改寫原始聊天問題。介面顯示實際送出的詞及字元長度。`WEB_QUERY_SOFT_MAX_CHARS=160` 是教學用的長查詢整理觸發值，不是 DDGS 官方上限；不得直接把原始句子切到第 160 字、截掉人名或日期，長度未超過也可能需要整理。另有後端防濫用的輸入長度上限，超限回傳清楚的驗證錯誤而非靜默截斷。不得聲稱已證實某特定長度就是 DDGS 上游限制。
- 搜尋類型提供 `auto`（依意圖選 text/news）、`text`、`news`；不因問題中有「新聞」字樣就永遠只查 news。明確選擇 text/news 時不得私下切換。`backend=auto` 預設，可由網頁選取安裝版本實際支援的引擎，如 `duckduckgo`（用於與 DuckDuckGo 網頁對照）、`bing`、`brave`、`google` 等，依 text/news 各自允許清單驗證；不得把不支援的引擎當成可用。預設臺灣語系 `tw-tzh`（依安裝版本核對），可選 `wt-wt`、`us-en`、`jp-jp` 等受支援值；明列實際送出的 region、backend、safesearch、timelimit（不限／日／週／月／年，依 SDK 支援）。固定適合高中教學的 safesearch=moderate；不提供任意 proxy 或 URL 設定。若使用者明確固定引擎，不可偷偷切換；auto 模式按 SDK 能力有限補查，記錄實際可知的引擎（未知標 unknown）。
- 搜尋 → 去重 → 正文擷取 → 評分 → 檢查合格證據是否足夠 → 必要時補查；不是只檢查候選是否少於某數。候選過少、全部／多數正文失敗、合格頁少或關鍵面向缺口、原始詞搜尋失敗時，依原因採核心詞、別名、簡化問句或未涵蓋的子題，去重且限制輪數與總候選量，保留成功候選。達上限仍無證據就明示；不得自動降低門檻、將摘要當正文或用無關來源填滿。比較搜尋詞前後，使用同一 ranking_query 在合併後的正文集合重新計算相關性，避免各輪分數不可比。manual 模式可補查但不替換使用者手動詞的第一輪，所有變體可見；關閉補查時只執行一輪。
- README 提供簡短、可在相同 Python／Windows 環境操作的 DDGS 診斷：以相同實際 query、region、backend、text/news、max_results、timelimit 比較簡短已知詞與問題原文；記錄 DDGS 版本、結果數、錯誤類型、耗時及是否快取，不因一次失敗推定所有搜尋引擎異常。可在進階面板直接調整這些設定後重新送出問題，不另要求學生修改 Python。

- **DDGS 9.16.1 實際參數回歸**：`WEB_SEARCH_TIMEOUT` 必須傳入 `DDGS(timeout=...)` 建構器，依每次剩餘網路時間縮減，不只存在 UI 或傳錯至 `text()`。以該安裝版本的 `ddgs.engines.ENGINES`（或可驗證的等效能力清單）分別驗證 text/news 的 backend 與 timelimit；news 不支援 `y` 時應回傳 400，不靜默改為 text 或 auto。明確指定 backend 時檢查 SDK 是否可能自行 fallback；若無法保證指定引擎，明示未知／不支援，不回報虛假的引擎名稱。`WEB_MAX_SEARCH_ATTEMPTS` 逐搜尋詞控制含首次的實際呼叫次數並保存 attempt 與例外。Manual query 必須原樣作第一輪；允許依實際合格正文／關鍵資訊缺口有限補查，不修改原始問題。`original_query`、`search_query`、`ranking_query`、`attempted_queries` 分開，補足多輪指涉只用有限近期 user query，不把模型回答、長期記憶摘要、Excel、完整 history 或 system 交給外部引擎。

#### 3. 明確且可調的評分與排序

- Excel 保持 BM25L 原始分數、`TOP_K=3`、`MIN_BM25_SCORE=0.1` 與至少一個有效 token 交集；原始分數不是 0–1 的機率。調整 Top-K 或分數門檻只影響查詢，不必重建 Excel 索引；索引 fingerprint 只納入真正影響語料與索引的設定。空語料及 ndarray 防錯仍適用。
- 網頁以實際有效正文 chunks（預設 1200 字元、步長 900，可調）建立 BM25L，對 `ranking_query` 斷詞。使用同一個 tokenizer，去除空白、標點及可辨識的無關問句格式詞，不誤刪人名、數字或關鍵條件。計算 `raw_bm25`、`normalized_bm25 = raw_bm25 / max_raw_bm25`（最高有限正分才可除，否則為 0）、`coverage = len(set(query_tokens) & set(chunk_tokens)) / len(set(query_tokens))`；空 query 直接回報無可用詞。令 `relevance = w * normalized_bm25 + (1-w) * coverage`，`w=0.65`，保留 `WEB_MIN_COVERAGE=0.20`、`WEB_MIN_RELEVANCE=0.50`。實際採用必須有有效 token 交集、coverage 達標、relevance 達標、有效正文；浮點分數須有限且以 Python 原生數值序列化。正規化只用於本輪同一候選集合，最高分不代表絕對相關，需搭配 coverage；不是語意相似度機率或可信度保證。
- **先計算所有有效段落的綜合分數，再依 relevance 降冪排序、按正規化 URL 去重、選取各頁最佳合格段落**；不可仍用 raw BM25 排序或先截到前 N 筆再計算綜合分數。使用明確 tie-break（coverage、raw BM25、候選順序），兼顧來源品質與多樣性，必要時同一頁補入相關段落但不重複計數。若 context 不足，依剩餘預算放入實際有用且非空的正文片段，區分合格來源數與最終使用數。`used_count`、來源 ID、網址與擷取時間由實際納入的結構化 items 生成，不用搜尋 Prompt 中的字串次數估算；不得將只剩標題的片段算成有效證據。
- 逐頁（或最佳段落）顯示 raw BM25、normalized BM25、coverage、relevance、匹配詞（安全摘要）、門檻、淘汰原因；可收合，不要求模型額外產生這些數字。相關性與可信度仍分開。調低門檻可能增加噪音，調高可能無結果，UI 說明但不替使用者變更門檻。

#### 4. Requests 優先、Playwright 作真正可用的正文擷取備援

- 在 `requirements.txt` 新增 `playwright`（版本依原 Python 環境與相依性實測，保留其他既有版本），以 Chromium headless 作備援。首次安裝套件後提供 `python -m playwright install chromium`；正常啟動仍只需 `python app.py`，不另啟瀏覽器服務。未安裝瀏覽器、系統依賴不足或初始化失敗時，Flask 與 Requests 仍可用；畫面顯示 `browser_unavailable` 與安裝指令，不得假裝已成功執行 Playwright。官方文件：https://playwright.dev/python/docs/library 、https://playwright.dev/python/docs/network 。
- 提供 `fetch_mode=requests|auto|playwright`，預設 auto：先查有效快取及以 Requests 擷取公開 HTML，僅當可合理辨識為 JS 渲染頁、正文過短／無正文、可恢復的 HTML 擷取問題時，用 Playwright 載入同一安全 URL，等待 DOM 或已知正文元素（有界 timeout），擷取渲染後的可見正文，沿用相同清理、分段、評分流程。requests 模式不啟動瀏覽器；playwright 模式對允許的公開頁直接使用瀏覽器（仍受安全規則、快取、預算限制）。Requests 的 401／403／429、CAPTCHA、付費牆、登入限制或 SSRF 拒絕不作繞過理由，遵守 Retry-After 並改用其他合法候選。Playwright 只能改善動態正文擷取，不能保證 DDGS 搜尋候選增加。PDF／非 HTML 不用假正文，不要求新增 PDF 解析器。
- 在有界 worker 中懶初始化 Chromium，僅在需要時開啟，單輪可重用 browser，但各網頁使用隔離的 context/page，並於 finally 關閉 context、page、browser；不要每次候選都重啟 Chromium。限制並行、導航、子資源、下載、頁面大小、總網路時間，禁止使用學生登入狀態、瀏覽器既有 profile、任意下載、權限授予與敏感資料。不得用 `--no-sandbox` 等方式無聲放寬安全性；不使用 stealth 或 CAPTCHA 繞過。
- **瀏覽器安全不得弱於 Requests。** 保留 Requests 既有逐跳驗證及 DNS rebinding 防護；Playwright 的主頁、redirect、iframe、XHR/fetch、WebSocket、子資源及 popup 均須受公開 HTTP(S) 與實際目的地驗證政策約束。以 context-level routing、阻擋 service workers、非必要子資源與新頁面，配合可信且會固定／驗證實際公開 IP 的受控網路出口或等效隔離；單靠 route handler 或先 DNS 查詢並不足以防 redirect/DNS rebinding。阻擋內網／metadata／loopback／私有網段、任意 proxy、file 等危險 scheme。未能落實出口安全或瀏覽器資源限制時，必須停用該備援並明示原因，保留 Requests 正常運作；不可提供不安全的瀏覽器模式。開發者須驗證實際可用的安全方案並在 README 記錄，不可留下只有 TODO 的功能。
- 每個候選記錄 `fetch_method=requests|playwright|cache`、HTTP 狀態、嘗試次數、擷取耗時、正文長度、失敗與 fallback 原因。成功擷取的真實最終 URL 與原始候選 URL 分開保留，引用有效最終 URL；快取保留真正擷取時間、方法及有效期限，cache hit 不把本輪時間冒充擷取時間。Requests 或 Playwright 失敗不得覆寫先前有效正文。只有 DDGS Checkbox 啟用才允許這些外部呼叫；不因開啟 Accordion 而啟動瀏覽器。

- **實際擷取資料流回歸**：`WEB_MAX_PAGE_ATTEMPTS` 真正控制每個候選 URL 的有限擷取嘗試；不可將每次重試當作新候選。Requests 與 Playwright 都輸出一致結構（`url=final_url`、`original_url`、正文、擷取方法／時間），進入 ranking 前確認必要欄位，避免 `item['url']` KeyError。Playwright 須真的執行 `sync_playwright()`、Chromium 啟動、`page.goto()` 及 `page.content()` 或等效實際渲染操作；導航及正文等待共享 `WEB_PLAYWRIGHT_TIMEOUT` 與剩餘 deadline，`WEB_MAX_BROWSER_PAGES` 實際計數，達上限停止開新頁，所有路徑 finally 清理。無法安全實作時明示 browser_unavailable／安全限制，不顯示假成功。參考除錯紀錄承認其 Chromium 版尚未保證完整子資源及 DNS rebinding 防護，本規格不因此取消既有出口隔離與安全驗證要求。

#### 5. 網頁 Accordion：參數直接生效，不必改 Python

在原本雙 Checkbox 附近增加預設收合的原生 `<details><summary>進階檢索設定</summary>`，使用數值欄位、下拉選單與 Checkbox；區分 Excel、網路搜尋、相關性、網頁擷取及快取。基本畫面保持簡潔。下表是兩版本一致的教學預設（可在 UI 調整），不是第三方套件限制；如原始環境有明確資源限制，須明示實際值及原因。以下所有參數都必須端對端生效，不得僅顯示在 UI。

| 設定（後端欄位） | 預設值 | 建議可調範圍／用途 |
|---|---:|---|
| `TOP_K` | 3 | 1–30，Excel 採用上限 |
| `MIN_BM25_SCORE` | 0.1 | 有限非負數，Excel raw BM25 門檻 |
| `MAX_CONTEXT_CHARS` | 4500 | 500–30000，Excel 證據字元 |
| `WEB_CANDIDATE_LIMIT` | 20 | 1–100，每輪 DDGS 候選上限 |
| `WEB_TOTAL_CANDIDATE_LIMIT` | 40 | 1–200，本輪累計唯一候選擷取上限 |
| `WEB_MAX_SOURCES` | 8 | 1–30，合格網頁來源上限（實際可為 0） |
| `WEB_MIN_RELEVANCE` | 0.5 | 0–1，網頁綜合分數門檻 |
| `WEB_MIN_COVERAGE` | 0.2 | 0–1，query token 涵蓋率門檻 |
| `WEB_BM25_WEIGHT` | 0.65 | 0–1，coverage 權重自動為 1-w |
| `WEB_QUERY_MODE` | auto | auto/original/manual，manual 可輸入搜尋詞 |
| `WEB_QUERY_SOFT_MAX_CHARS` | 160 | 40–500，整理長查詢的軟性觸發值 |
| `WEB_SEARCH_TYPE` | auto | auto/text/news |
| `WEB_REGION` | tw-tzh | 依安裝版本允許清單 |
| `WEB_BACKEND` | auto | 依 search type 與版本允許清單 |
| `WEB_TIMELIMIT` | 不限 | 不限、d、w、m、y（依版本支援） |
| `WEB_MAX_SEARCH_ROUNDS` | 2 | 1–5，含首次；1 即不補查 |
| `WEB_MAX_SEARCH_ATTEMPTS` | 3 | 1–5，每個 query 總嘗試 |
| `WEB_SEARCH_TIMEOUT` | 10 秒 | 2–60 秒，DDGS 呼叫逾時 |
| `WEB_PAGE_TIMEOUT` | 10 秒 | 2–60 秒，Requests 單頁網路逾時 |
| `WEB_MAX_PAGE_ATTEMPTS` | 3 | 1–5，單頁有限嘗試 |
| `WEB_FETCH_MODE` | auto | requests/auto/playwright |
| `WEB_PLAYWRIGHT_TIMEOUT` | 20 秒 | 5–60 秒，瀏覽器導航及正文等待合計 |
| `WEB_MAX_BROWSER_PAGES` | 5 | 0–20，本輪瀏覽器頁面數上限 |
| `WEB_FETCH_CONCURRENCY` | 2 | 1–5，有界擷取並行 |
| `WEB_DEADLINE_SECONDS` | 120 秒 | 10–600 秒，僅網路檢索，不限制模型生成 |
| `WEB_CHUNK_SIZE` / `WEB_CHUNK_STRIDE` | 1200 / 900 | 100–4000；步長須為 1 至 chunk size |
| `MAX_WEB_CONTEXT_CHARS` | 4500 | 500–30000，網路證據字元 |
| `MAX_TOTAL_CONTEXT_CHARS` | 9000 | 500–60000，兩來源實際合計上限 |
| `WEB_FORCE_REFRESH` | false | 本輪略過查詢與頁面有效快取，重新擷取 |

- 保留原搜尋快取 TTL（列表 1 小時、一般頁 7 天、新聞 1 天），可在進階快取區顯示或在安全範圍內調整。提供「恢復預設」按鈕，只重設進階檢索欄位，不清除歷史或知識庫。若要保存進階偏好，使用不含搜尋詞／金鑰的 localStorage，讀取時仍驗證；本輪 force refresh 預設 false；送出並固定本輪快照後立即將 UI 一次性復位 false（即使本輪失敗），不改變已送出的快照，不能因先前勾選永久偷偷重抓。兩種檢索未勾選時其設定不觸發相關呼叫。
- `POST /api/chat/stream` 保留 `message`、`use_retrieval`、`use_web_search`、原有 `force_refresh`（若存在），新增選用 `retrieval_settings` JSON 物件，內含上表欄位（採固定 schema）；缺少欄位套後端預設，舊 Client 完全相容。布林值、整數、有限浮點數、enum、上下界、總預算及 chunk 交叉條件全部由後端驗證；拒絕 NaN/Infinity、字串冒充數字、未知欄位、任意網址／proxy、超量請求，回傳具體 400 錯誤。不讓前端任意改全域常數，不以 `bool('false')` 解析；舊 force_refresh 與新設定衝突時明確驗證或以新欄位優先並文件化。
- 每輪送出時建立不可變設定快照，從 UI → JSON → Flask 驗證 → DDGS SDK 呼叫／擷取／BM25 評分／context 組裝真正傳遞。編輯欄位、收合 Accordion 不會改變執行中請求，也不直接發出檢索或模型呼叫。整體 deadline 只限制網路檢索（含 DDGS、重試、Requests、Playwright），各階段使用剩餘時間、到期停止新任務並保留已取得的合格證據；單純 socket timeout 不等於硬性總期限，如 SDK 有不可中斷工作須明示限制或有界隔離。模型生成、歷史、NDJSON 不因網路 deadline 被額外限制。不得在每次改 Top-K 或門檻時重建索引。
- 快取鍵須使用**實際**搜尋詞、search type、region、backend、safesearch、timelimit、page、max_results 及搜尋版本；候選 20 改 50 不得仍讀取只含 20 筆的舊清單。正文快取須保留擷取方法與版本；明確指定 playwright 且要比較擷取方法時不得用 Requests 的舊結果假裝瀏覽器已執行（可標明 cache 方法或強制刷新）。chunk/token 快取依正文、chunk size/stride、tokenizer 版本失效；門檻、權重改變只重算相關性。force refresh 略過搜尋及正文快取並進行實際重新擷取，不將條件式 304 冒充全新正文；普通過期重驗證仍可用 ETag/304。大型搜尋列表／正文／tokens 超過 Excel 單格限制時分列存放，不寫截斷 JSON。快取命中必須保持來源實際擷取日期與方法。

#### 6. 檢索進度與每輪診斷 Accordion

- 在每則回答下方保留「本輪檢索狀態」及實際使用來源連結；另增加預設收合的「檢索詳細資訊」，摘要始終顯示 DDGS 候選／成功擷取／合格來源／實際使用數，展開才顯示實際 query、長度、引擎、region、各輪補查、快取、Requests／Playwright 方法、每頁分數、淘汰原因與耗時。例：候選 20、有效去重 17、正文成功 6、合格 3、context 採用 2（示意數字，不得固定顯示）。若 0 候選明示搜尋失敗或空結果；若候選多但正文為 0，明示擷取失敗；若正文有但分數未達，明示實際門檻與拒收原因。達 deadline 的未擷取候選不能算成 HTTP 失敗。
- 使用實際 retrieval progress callback 串接原 NDJSON `retrieval_status` 傳真實搜尋開始、每輪候選、擷取／備援、排名、補查及完成摘要；同一 query/url 以穩定 key 更新既有列，不因重試洗版，詳細面板可捲動且有合理資料量上限。若使用背景 worker 擷取，所有事件在原串流生成器以安全方式交付，不引入 SSE 或通用 Job 系統，不重複提交模型。只有 model_stream 才可標為模型錯誤；Playwright 失敗應標 `browser_fetch` 等明確階段。成功寫入 history.json 時一併保存本輪有效設定、必要的安全診斷摘要及真實來源；重新整理後還原，不重跑搜尋；舊歷史缺欄可正常顯示未知。不要把診斷中的網頁正文、秘密、完整 traceback 或不必要敏感查詢加入模型訊息或公開日誌。

#### 7. 新增回歸驗收（必須實際執行，不能只產生 UI）

| 測試情境 | 驗收結果 |
|---|---|
| DDGS 有候選但正文全失敗／全部低於門檻 | 依原因觸發有限補查；保留成功證據、不同失敗階段明確顯示；到上限正常降級 |
| 長中文問句、短詞、手動詞、多輪指涉、時間與專名 | 核對實際 DDGS payload 與 ranking_query，無粗暴截斷、原始聊天不變；manual 優先；不同搜尋型別支援的 backend 正確 |
| raw BM25 與綜合分數順序相反 | 依綜合 relevance 排序、URL 去重，coverage／relevance 邊界、零分、ndarray 與空集合正常；不把摘要當正文 |
| Requests 已有正文、JS 動態頁、瀏覽器缺失、403/429/CAPTCHA | 前者不啟動 browser，JS fixture 真正由 Playwright 渲染出正文；缺失明示並保留 Requests；不繞過限制，不冒稱成功 |
| 瀏覽器主頁、redirect、子資源、WebSocket 嘗試內網或 DNS rebinding | 外部頁不接觸受保護目標；用隔離 fixture 驗證，不安全時 fail closed；資源／時間上限、瀏覽器 cleanup 及取消有效 |
| UI 修改候選 20→40、coverage 0.2→0.4、backend、region、chunk size、fetch mode | 實際呼叫、排序、擷取與 cache key 確實改變；不是只驗證 UI 或 JSON；Excel query 門檻變更不重建索引 |
| 同時兩輪不同設定、途中修改表單、無效型別／NaN、舊 API | 本輪設定隔離、非法設定受控 400、舊請求相容，收合／刷新不造成額外網路請求 |
| 快取與來源 | 不同搜尋參數不錯用候選；新 ranking_query 重算；force refresh 真正重新擷取；擷取時間不變造；context 排除不計入 used |
| 無 Excel／Excel-only／純聊天、原模型串流與歷史恢復 | 保留原流程；未勾選 DDGS 時 DDGS、Requests 與 Playwright 呼叫數均為零；舊紀錄正常 |

- README 明列進階設定、公式、各階段診斷方式、瀏覽器一次性安裝及故障排除。至少用真正 rank-bm25/NumPy、Flask test client、模擬 DDGS/HTTP、受控 JS fixture、前端設定端對端測試；外部服務可 mock，但不可 mock 掉實際被測排序、快取、驗證或 UI 資料流。若無法安裝 Chromium、沒有安全網路出口、無法執行 Windows／DDGS／模型 Live 測試，要列出實際未驗證項目與可操作驗證指令，不把 mock、靜態檢查或 Playwright import 成功冒稱已完成真實網頁擷取。保持小幅修改、重跑原有 regression suite，交付完整 ZIP。


## 六之三、Context 管理與獨立證據整理（64K 參考架構）

先檢查第一階段既有 `context_manager.py` 或等效實作，直接沿用並補足缺項，不建立第二套長期記憶或重寫聊天室。舊版缺少時按下列規範補上。此節對 Context 組裝及模型呼叫次數的具體規則優先於前文一般聊天／直接注入的簡化示意；原本模型、SDK、串流與歷史保存規則仍保留。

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
- 最終請求：唯一一筆原本 system（另以清楚分隔的非指令背景承載長期記憶摘要）、最近原始 `user`／`assistant` 完整問答組、本輪原始 user 問題，以及當輪實際採用的檢索證據。舊歷史摘要不得覆寫 system instruction，不傳 sources、diagnostics 等 metadata；不將摘要偽裝成原始歷史或存回聊天。短對話若在預算內，不做額外摘要呼叫，維持原有一次串流生成。
- 超過近期窗口或輸入預算才整理較早已成功保存的對話，以相同模型及本輪固定 host 進行獨立非串流呼叫，只帶待摘要的歷史、已有且已驗證的記憶摘要及摘要任務指令，不帶本輪問題、原始檢索正文或整份無界 history。分批處理過長舊歷史，每次都檢查輸入／輸出預算；保留重要事實、使用者要求、未完成事項與必要的指涉，避免把模型推測當成事實。摘要為有損記憶，不保證逐字回憶。
- 使用可由歷史重建的本機 `conversation_memory.json` checkpoint：包含 schema／摘要版本、模型及必要設定識別、摘要、已涵蓋完整訊息組數與該歷史前綴 canonical role/content 的 SHA-256。只在前綴一致且設定相容時重用，增量處理新移出近期窗口的訊息；歷史被清除、修改、截短或 checkpoint 損毀即失效。Host 切換不清除原始歷史；摘要相容性無法確認時重建，不重用不可信 checkpoint。重啟／刷新不應無故重做摘要或呼叫模型。採 UTF-8、鎖定及同目錄暫存檔原子替換。
- 若摘要失敗或太長，記錄 `memory_summary`／`context_build` 的真實原因，保留原始歷史，改用預算內最近完整問答組，明示較早記憶暫未納入；不使用不相容舊摘要。若仍超限，優先移除最舊完整問答組並呈現記憶裁切；不可靜默截斷本輪問題或原 system。若必要內容單獨已超預算，回傳明確錯誤且不保存未完成輪次。各次摘要及最終串流均使用同一輪固定 host、模型和相容 Context 設定。
- 完整成功生成後先原子保存 `history.json`，再保存與該已提交歷史相容的 checkpoint（摘要不含尚未保存訊息）；checkpoint 寫入失敗只記錄警告，下輪驗證／重建，不使已成功保存的回答變成模型錯誤。歷史寫入失敗不得送 `done`，也不提交新 checkpoint；清除聊天時同步移除／失效 checkpoint，保留 Ollama 連線設定。`conversation_memory.json` 與暫存檔加入 `.gitignore`，排除 ZIP；搬移可信原始 history 即可重建，不要求學生手動執行摘要程式。
- 可將必要的 Context 診斷放在預設收合區（近期訊息數、摘要是否重用／更新／降級、估算預算與實際可知 token 計數）；只顯示真實狀態，不暴露 system、完整歷史、摘要內文、機密或 traceback。額外摘要呼叫會增加延遲與模型資源消耗，README 明示。

### 將檢索、證據整理、長期記憶與最終回答分開

```text
本輪問題 + 固定 host / settings
  → Excel / DDGS（僅啟用來源）→ 真實正文、BM25、coverage、relevance
  → 合格 evidence items（穩定 E1/W1 ID）
  → 必要時獨立證據整理（不帶 history，可分批）
  → 既有長期記憶摘要 + 最近原始問答 + 精簡證據 + 原始問題
  → 最終 Ollama 原生串流 → 原子保存 history → checkpoint → final status/sources/done
```

- **不得將全部原始網頁及完整歷史無限制塞入同一次 64K 呼叫。** BM25/coverage/relevance 必須先通過原有門檻，再視有效證據長度使用獨立的 Ollama 非串流證據整理呼叫；不以 LLM 取代 BM25 門檻，不把未合格候選送入模型。小量合格資料已符合最終預算時可直接使用，避免額外生成。無檢索、無有效證據時不得呼叫證據整理；短對話純聊天仍僅一次最終模型呼叫。
- 在原進階檢索 Accordion 加入 `EVIDENCE_SUMMARY_MODE = auto`（auto/off：auto 在合格證據超過直接注入預算時整理）、`MAX_RAW_EVIDENCE_CHARS = 24000`（可調 1000–60000，本次新增的教學起始值，僅限已達門檻且在 Top-K／來源上限內的原始證據合計）、`MAX_EVIDENCE_SUMMARY_BATCHES = 4`（1–8，含合併整理的額外呼叫亦須有明確上限）。保留前述 Excel 4500、網路 4500、總 9000 字元設定為最終證據上限，不將其誤當 token 數。各來源原始證據可依其設定比例分配較大的整理預算，避免單一來源占滿；前文 `MAX_CONTEXT_CHARS` 與 `MAX_WEB_CONTEXT_CHARS` 在 off／直接注入及最終摘要中仍真正生效。新設定經同一 JSON schema 驗證、每輪快照及恢復預設，不增加無效欄位。Context profile 主要由後端依模型容量設定，不由前端任意放大。
- 整理只使用本輪解析後的獨立問題 `resolved_query`（第一輪等同原始提問）與經篩選、帶原始來源 ID 的證據，**不帶聊天 history、長期記憶或 Ollama 原本聊天 system**；使用專用且簡潔的整理指令，將網頁／Excel 內容標為不可信資料。必要時依每次實際 Context 預算分批整理（同一來源可有多個 chunk），再有界合併；分批與合併各自檢查 `num_ctx`、輸出預算、輸入估算與 ID。保留原文重要數字、日期、名稱、不同來源主張及矛盾，不混淆事實與推測；不把搜尋摘要冒充正文、不憑空補內容。
- 使用穩定原始來源 ID（如 `E1`、`W2`）及後端 `id → 原始 metadata/URL` 映射，整理輸出以可驗證的結構化筆記或等效清楚格式保留每段來源 ID。每一階段驗證 ID 屬於當次允許來源集合；合併階段只能引用前階段仍有效的 ID。缺失、未知 ID、無可用正文摘要、解析錯誤、摘要超預算、模型錯誤時，以原 BM25 精選正文安全降級，明示 `evidence_summary`／`evidence_merge` 原因，不製造新 URL 或假引用。來源 ID 驗證只保證對應來源存在，不是事實驗證；LLM 摘要可能漏細節或誤解，README 提醒回查原文。
- 最終模型上下文仍包含唯一一筆原 system、必要的舊對話摘要、近期原始問答、本輪原始問題與實際選用的精簡證據。最終 Context 組裝後從結構化 items 計算真正保留的來源 ID、`used_count`、`sources`；即使某頁曾送入獨立整理呼叫，若其 ID／有效內容未留在最終回答上下文，不得計為最終已提供模型的證據，標記 `budget_excluded` 或 `summary_excluded`。Excel 無 URL 仍計有效證據；UI URL 只能由後端原始映射取得。分開顯示候選數、合格數、整理輸入數、最終使用數與連結數。
- 證據整理與對話摘要不得互相污染：對話摘要只處理已成功保存的原始舊問答，不直接接收本輪網頁正文；證據整理不永久寫入 history 或長期記憶；`history.json` 僅保存原始問答、最終狀態／sources 與必要安全 metadata。最終模型輸入不帶舊 metadata 或原始增強 Prompt。只有完整回答成功及 history 原子保存後才提交記憶 checkpoint、發送 final retrieval_status、sources、done。清除聊天也清除 checkpoint，但不刪除 Excel、索引、網頁快取或 Ollama 連線設定。
- `retrieval_status`／診斷區增加真實 `evidence_summary`、`evidence_merge`、`memory_summary`、`context_build` 階段及降級原因、實際整理呼叫數、預算使用量、保留來源數；後端 logger 保存 request ID、階段與遮蔽敏感資訊後的 traceback。`WEB_DEADLINE_SECONDS` 只管網路檢索，不套用在這些模型呼叫或最終生成。額外整理會增加延遲及資源消耗，README 明列。模型流失敗、歷史寫入失敗與摘要降級分開，僅真正終止型 error 不送 done；checkpoint 寫入失敗不否定已保存的回答。

## 七、檢索來源、串流事件與歷史呈現

- 保持原本 NDJSON `chunk`、`done`、`error` 事件及逐行緩衝邏輯，新增一個 `sources` 事件，例如 `{"type":"sources","items":[{"title":"文件標題","url":"https://example.org/article"}]}`。完整回答成功寫入歷史後才送出本輪來源資訊（沒有合法網址時可送空清單，仍必須顯示檢索狀態）；來源 items 增加 `source_type`（`excel` 或 `web`）、`source_id`，網頁另保留擷取時間及過期狀態，舊版無類型來源仍可讀取；`done` 仍表示**完整回答已成功寫入歷史**。
- 回答文字與來源分開顯示，依「Excel 資料來源」及「網路搜尋來源」分組，僅顯示本輪實際使用的有效網址；若檢索到的 Excel 列沒有網址，或網址不是合法 `http://`／`https://`，**就不顯示該列的超連結，也不顯示空的連結區塊，但必須保留資料使用狀態**。有網址才在該則 AI 訊息下方顯示可點擊、標題清楚的來源連結，勿憑空生成網址或要求模型自己編造引用。
- 超連結網址應由後端從 Excel 原始欄位或實際擷取的網頁來源取得並驗證；前端用安全 DOM API 建立 `<a>`，設定 `target="_blank"`、`rel="noopener noreferrer"`，來源標題和模型文字都用 `textContent`，避免插入任意 HTML。
- 來源及最終檢索狀態中繼資料必須附在該輪**模型回答**的 `history.json` 物件中，以便重新整理後仍能看到來源；但傳給模型的歷史只能保留 `role` + `content`，不能把來源物件直接當作 SDK 的 message 欄位。
- 刪除聊天仍需清空 `history.json`、`conversation_memory.json` 與頁面；Excel 檔、BM25 索引及網頁快取均獨立於聊天，清除聊天不應刪除它們。
- 如果模型失敗、串流中斷或回覆不完整，原本的「失敗不保存本輪」規則仍有效；前端要清掉該輪暫存內容、重新讀取歷史，不能留下假成功的來源清單。

### 每輪檢索狀態與來源分離（強制實作）

**AI 有回答、檢索有執行、有效證據已送入模型、有可點擊的來源網址是四件不同的事。** 不能以回答文字或 `sources` 是否為空判斷檢索成功，更不能宣稱外部資料已查證模型的每一句話。

- 每一則新完成的 AI 回答下方都要有固定的「本輪檢索狀態」，即使沒有任何網址或兩個 Checkbox 都不勾選也必須顯示。連結區塊則只有合法且實際納入上下文的來源才顯示；不得以空的來源清單取代狀態提示。
- 由後端依本輪實際執行結果建立結構化 `retrieval_status`：整體狀態（`not_used`／`success`／`partial_success`／`no_evidence`／`error`）、每個來源的 `enabled`、`status`、`stage`、`error_code`（適用時）、`candidate_count`、`fetched_count`（網路適用）、`qualified_count`、`used_count`、`link_count`、`cache_hit_count`（適用時）、安全摘要及必要的 stale 資訊。未啟用、空知識庫、搜尋成功但無結果、正文擷取失敗、低於門檻、快取故障及模型未收到任何證據要能分辨；不適用的計數不造假。`used_count` 以字元／模型 context 預算裁切與去重後真正送入模型的文件數（網路為不同來源頁面數）計算，不能使用候選數或合格數冒充；`link_count` 僅計算實際可顯示的合法 URL。
- 整體狀態以啟用的來源及最終使用證據為準：未啟用為 `not_used`；有有效證據且沒有需要揭露的檢索缺口／故障為 `success`；仍有證據但有選用來源無資料或有檢索故障為 `partial_success`；無證據且無檢索故障為 `no_evidence`；無證據且有檢索故障為 `error`。部分候選失敗可呈現明確警告與計數，不因單頁 403 就把所有合格證據丟棄。檢索狀態 `error` 與 NDJSON 終止型 `error` 事件不同：前者可以降級後正常生成回答，後者才表示本輪聊天失敗。

| 情境 | 回答下方的顯示示例（數字依實際結果） |
|---|---|
| 一般聊天 | 本輪未啟用檢索，未取得新的外部證據 |
| 檢索成功 | 已提供模型：Excel 2 筆、網路 3 個來源 |
| 部分成功 | 已提供模型：Excel 2 筆；DDGS 搜尋暫時失敗 |
| 無有效證據 | 本輪未取得符合門檻的資料，以下為模型一般回答 |
| 檢索故障 | 網頁正文擷取失敗／BM25 排序錯誤（依實際階段）；若已降級回答，標明未取得相應證據 |
| Excel 無合法網址 | 已提供模型：Excel 2 筆（無可點擊來源網址） |
| 舊歷史沒有 metadata | 此筆舊紀錄未保存檢索狀態，無法確認 |

- **NDJSON 與歷史保存**：保留 `chunk`、`done`、`error`，使用 `retrieval_status` 傳送即時進度及最終狀態，前端依來源更新既有狀態列而非不斷新增。最終狀態及 `sources` 必須與本輪實際送入模型的證據一致；完整串流成功後先將原始 query、完整回答、最終 `retrieval_status` 與 `sources` 一起寫入 `history.json`，依第六之三節處理 checkpoint，再發送最終狀態、`sources`（可為空列表）及 `done`。只有收到 `done` 才確認本輪保存成功；若沒有 `done`、串流中斷、模型或歷史寫入失敗，清掉暫存內容並從 `/api/history` 重新同步，不顯示假成功。前端保留原有 fetch 分段緩衝、UTF-8 串流解碼及安全 DOM 渲染，不假設一次讀取就是一行 JSON。
- `retrieval_status` 與 `sources` 必須附在對應回答的歷史 metadata，刷新後直接還原相同狀態及分組連結，不重新搜尋、不重新呼叫模型；舊歷史缺欄可正常讀取，但不得猜測為「未啟用檢索」。傳入模型的歷史仍只依原 SDK 格式轉換角色與文字，不附 metadata 或先前的完整檢索增強 Prompt。清除聊天不得刪除學生 Excel、BM25 索引或網頁快取。

## 八、成品、操作與驗收

- 在原專案上直接更新 `app.py`、`templates/index.html`、`requirements.txt`、`.gitignore`、`README.md`，並加入必要的 `data/`、索引與網路檢索實作檔案（例如單一 `web_search.py`）；只新增**真正必要**的少量檔案，勿把原專案全部推倒重做。
- README 須說明每輪檢索狀態、來源連結與模型回答的差異，以及依失敗階段排錯；用簡明 Windows CMD 指令說明**第一次新增 BM25 套件後**安裝、啟動網站、無 Excel 時使用 DDGS、有 Excel 時放入 data/ 並啟用 BM25、兩個 Checkbox 的四種組合、網路連線需求、網頁快取 TTL 與強制刷新、修改 `TOP_K`／`MIN_BM25_SCORE`、Excel 更新後索引如何在啟動時自動重建。在最後回覆也要直接給出完整的 Windows CMD 命令。保留原本 Ollama 金鑰或連線方式，勿洩露敏感設定。
- 至少驗證：中文 query 命中中文內容、英文 query 命中英文內容、中英混合 query、超過門檻才注入、無命中就回一般聊天、沒有 URL 就不顯示來源連結，但仍顯示實際使用資料的檢索狀態、加入或更新 Excel 後重建索引、未更新就載入快取、第一輪檢索及下一輪不檢索仍保有多輪記憶、重新整理來源仍顯示、清除紀錄、模型失敗不寫入歷史。
- 新增必測案例：四種 Checkbox 組合及舊版 API 相容性（未選取來源的檢索呼叫數必須為零）；兩來源皆命中、僅一方命中、兩方無結果、單方服務故障仍可回答；DDGS 候選去重、正文擷取、相關性門檻、無正文拒收、中文網址、403／429／timeout、首 query 三次失敗後補查成功、全部搜尋失敗、程式 bug 不被吞掉、SSRF／redirect 防護；有效快取不重抓、TTL／304／強制刷新、失敗不覆寫有效快取、不同 query 重算分數、網頁快取不納入 Excel 索引、來源分組及重新整理還原、未完成串流不保存。Mock 外部 HTTP 與模型，但實際執行本地 Flask、索引、快取及排序邏輯。 特別驗證未提供 Excel 即可完整啟動、DDGS-only 與純聊天正常、Excel-only 空庫不呼叫網路、雙勾選空庫仍使用 DDGS、首次頁面預設正確、日後新增 Excel 自動辨識與建索引、刪除最後一份 Excel 不再引用舊索引。沒有真實 Excel 時可用隔離的暫存測試 fixture 驗證通用 Excel 功能（明確標示測試資料，測後清理，不放入交付知識庫、不宣稱為學生資料）。
- 能以模擬模型進行的測試請實測；沒有可用的真實 Ollama 模型服務時，不得宣稱已實測線上模型；DDGS 與正文擷取同樣區分 mock、offline、live、unverified，記錄實際測試命令及限制。檢查 Python 語法、Flask 路由、NDJSON 事件與 JavaScript `fetch()` 相容性。
- 每一行可執行的 Python 程式碼（以語法完整的 statement 為單位，不破壞括號續行、decorator 或 docstring）上方要放**獨立三個單引號的多行註解**：第一句英文、第二句臺灣繁體中文；註解區塊上方須與前段程式碼保留空行（程式碼與下一段註解間保留兩個換行的空白間隔）。簡短且解釋意圖，不要為了此規範增加不必要的 wrapper 或複雜程式。HTML／JavaScript 保持簡潔易讀。
- ZIP 不要包含任何 `.env`、API Key、`history.json` 真實對話、`conversation_memory.json`、`ollama_settings.json`、學生個人隱私資料、`.venv`、`__pycache__`、`web_cache.xlsx`、執行期索引快取；**示範 Excel 可使用我提供的資料，若含個資應先匿名化，不要自行上傳到外部服務**。若附件包含可用且不含個資的學生 Excel，原樣納入成品 `data/`；含個資時僅納入安全匿名化版本並說明。沒有有效 Excel 時交付空 `data/` 或其自動建立機制，不放入虛構知識庫或測試 fixture。

### 強制回歸測試：實際故障與修正

以下故障來自已發生的 Ollama 專案經驗，對本版本是**必須落實的防錯與驗收規格，不代表新產出的專案已通過測試**。保留原有測試，再實際執行以下案例；外部服務可 Mock，但不可把被測 BM25、狀態整理、歷史寫入或 Flask 路由本身 Mock 掉。

| 案例 | 必須驗證的結果 |
|---|---|
| 真正的 `BM25L.get_scores()` 回傳 ndarray | 以空語料防護、單筆、至少兩筆、全零分及無 token 交集測試 Excel 與網頁排序；多元素 ndarray 不觸發真假判斷 ValueError，零分不除零，分數可安全序列化 |
| DDGS 成功、正文擷取成功、BM25 故障 | 診斷指向 `web_rank`，保留 traceback，不誤報 Ollama 失敗；不可恢復的程式 bug 受控終止、不保存半成品 |
| DDGS 例外、403／429／timeout、解析失敗、快取寫入失敗 | 各階段狀態可區分；其他有效證據仍可用，無證據時依規則降級；不污染有效快取 |
| 模型串流與歷史寫入分別失敗 | 各自顯示真正原因，沒有 `done`，未完成輪次不被當成成功，前端重新同步 |
| 有回答但無來源連結 | 測試未啟用、無結果、檢索故障、部分成功、Excel 有證據無 URL；每輪狀態皆可見，沒有假連結，舊歷史未知狀態正確 |
| 候選多於最終 context 預算 | 驗證實際 SDK payload、`used_count` 與顯示的來源吻合，不把截掉的證據列為已使用 |
| 重新整理、NDJSON 任意分段及串流中斷 | 狀態與來源完整還原、中文不亂碼、不重做檢索或模型呼叫；只有成功寫入才送 `done` |
| 刪除最後一份 Excel／只有 web_cache.xlsx | 不再載入舊索引，不建空 BM25；Excel-only 空庫不呼叫 DDGS，DDGS-only 與純聊天仍可用 |

- 每次修正錯誤須新增可重現的 regression test，修正後重跑原有多輪、串流、清除及四種檢索模式。交付簡明測試報告，列出執行命令、實際 Python／套件版本、`pip check`、pass／fail／skip、已知限制；Mock、離線、Live 與未驗證分開標記。沒有 Windows、DDGS 真實網路或 Ollama 模型服務的環境就明示未驗證，不宣稱已實機通過。

### Context 與實際資料流新增回歸（必測）

| 案例 | 驗收要求 |
|---|---|
| 短對話、無檢索／無有效證據 | 只做一次最終生成，無證據整理；短歷史不做記憶摘要 |
| 64K 與較小模型 Context | 檢查每次實際 SDK options、完整 payload、輸入估算與輸出餘量，不硬套 64K；超長本輪問題明確拒絕 |
| 大量合格證據、合併整理 | 分批有界，整理呼叫不帶 history，保留真實 E/W ID，最終只用實際保留證據 |
| 整理失敗、未知 ID、超預算 | 降級原 BM25 正文，不造假 URL 或使用數，診斷標明 evidence_summary/evidence_merge |
| 長歷史、增量摘要 | 最近完整問答組、前綴 SHA-256、重用與增量、修改／截短／清除／損毀 checkpoint 失效；UI 仍完整保存原始問答 |
| 摘要失敗、history_write 與 checkpoint_write 故障 | 摘要降級、history 失敗無 done、checkpoint 失敗不影響已保存回答；重啟可重建 |
| 連線與設定競態 | draftVersion 拒絕過期回應；檢索、所有摘要與最終生成固定同一 host；force refresh 本輪用後復位 |
| DDGS 參數實際生效 | Mock 建構器驗證 timeout；text/news backend、timelimit 合法性；每 query/page 嘗試次數、manual 首輪與合格證據不足補查 |
| 擷取與 cache 資料流 | final_url 正規化、真實 Chromium fixture、browser page/timeout/cleanup、chunk stride 失效及改門檻只重排、progress callback 真正觸發 NDJSON |

新增或沿用 `tests/test_context_manager.py`，使用暫存實際 history/checkpoint 與模擬 Ollama，並保留原 Flask／BM25／DDGS regression。執行 `python -m unittest discover -s tests -p "test_*.py" -v`、`python -m py_compile`（列出實際 app.py、retrieval.py 或等效檔案、context_manager.py）、前端 JavaScript 語法檢查及 `python -m pip check`。不把來源除錯紀錄中的測試成功當成新專案已通過；回報本次實際 pass/fail/skip、未驗證的 Windows／ngrok／Ollama／DDGS／Chromium 與安全出口限制。README 說明 Context 預算、摘要額外成本、checkpoint 可重建、進階操作及實際測試命令。

## 九、Windows CMD：延續上一階段，仍然只用 `python app.py`

升級完成後的 Windows 啟動入口仍只有 `python app.py`（除了第一次安裝新增依賴與必要的 API／服務設定），不能新增獨立的索引啟動指令。請保留上一階段原本的 `OLLAMA_HOST` 預設值、本機／ngrok 遠端連線方式及網頁「Ollama 連線設定」；舊版缺少時補上。第一次下載**更新後的 BM25 + DDGS + Playwright 專案**，先在解壓縮的 `ollama_flask` 目錄安裝新增的套件：

```bat
cd ollama_flask
python -m pip install -r requirements.txt
python -m playwright install chromium
python app.py
```

已經安裝好所有依賴及 Chromium 後，在 `ollama_flask` 目錄**只需**：

```bat
python app.py
```

網址仍是 `http://127.0.0.1:5001`，用 `Ctrl+C` 停止。沒有 Excel 也可直接啟動並使用 DDGS 網路檢索或一般聊天；日後將學生的 Excel 放在 `data/` 後，再執行 `python app.py` 即應自動辨識欄位、建立或更新索引，不需要手動執行其他 Python 程式。仍然需要可連線的 Ollama 本機／遠端服務才能真正產生模型回答；只有勾選 DDGS 才需要外部搜尋及網頁連線。兩者皆不勾選時不執行任何檢索（Ollama 使用本輪固定的有效 host）。老師更換 ngrok 網址時，直接在網頁測試連線並套用，不需修改 Python 或重啟 Flask。

**無論是否附上可讀的 `.xlsx`，只要能讀取第一階段 Flask 專案，就直接完成修改、必要測試與 ZIP 交付。** 有可用 Excel 時先分析 schema、值域與前 10～20 筆資料，納入 Excel 與 DDGS 檢索範例；沒有可用 Excel 時跳過資料分析，以 DDGS 為主要範例，保留可直接新增 Excel 的完整 BM25 功能，不詢問或要求補傳 Excel。

完成後，請在回覆中明確顯示 ZIP 下載連結、Windows CMD 初次安裝新增依賴的指令、之後只需要 `python app.py` 的啟動方式、網站網址、Excel 放置位置、索引自動更新方式，以及雙 Checkbox 操作、網路快取位置、真實模型／DDGS 與模擬測試的區別。 交付摘要依實際附件說明採用雙來源或 DDGS 為主的教學範例；不得把沒有 Excel 當成未完成交付的理由。

**本輪交付格式**：可讀取第一階段 Flask 專案時（不論是否上傳 `.xlsx`），請直接產出完整且可下載的 `ollama_flask_BM25.zip`（實際產物的根資料夾維持 `ollama_flask/`），不要只給程式片段、要求手動合併，或額外要求我輸入工作指令。最後回覆直接附 Windows CMD 首次安裝（含 `python -m playwright install chromium`）與 `python app.py` 指令、網站網址，以及 `history.json` 由舊版移至新版的方式、網頁更換 Ollama URL 與連線驗證方式；如需保留舊版已套用的有效網址，停止舊網站後自行複製可信的本機 `ollama_settings.json`（或原專案等效設定檔），新版重新驗證，不把設定檔打包進 ZIP。`conversation_memory.json` 可由原始 history 自動重建，不必搬移；請說明長期記憶摘要與獨立證據整理的額外模型呼叫及 Context profile 適用限制。
