# Music AI Toolkit｜音樂辨識、樂譜與編曲服務

以學生「音檔 → 樂譜 → 指定樂器、移調、難度、預覽與下載」為第一優先。Colab T4×1 與 Kaggle T4×2 使用相同 API、輸出格式和 Python Client。不同 GPU、模型版本和浮點運算不保證逐位元相同的輸出。

## 1. Notebook：啟動與生成

1. 依環境開啟 `Colab_MusicAI.ipynb` 或 `Kaggle_MusicAI.ipynb`。選擇 T4 GPU（Kaggle 啟用 Internet）；Notebook 自含程式、樂器資料及範例產生器，無須另上傳 Python 檔。
2. 需要遠端 API 時才取得 [ngrok authtoken](https://dashboard.ngrok.com/get-started/your-authtoken)。使用 MuScriptor 時先登入 Hugging Face，接受 [Medium 權重授權](https://huggingface.co/MuScriptor/muscriptor-medium)，取得 [read token](https://huggingface.co/settings/tokens)。第 1 步優先讀取環境變數 `HF_TOKEN`，其次自動讀取 Colab／Kaggle Secrets 的 `HF_TOKEN`（需開啟 Notebook 存取權限）。第 3 步先檢查已快取的模型權重與設定檔，缺少時才安全詢問 Token；按 Enter 可嘗試既有 HF 登入，失敗仍可使用 Basic Pitch。Token 不寫入 Notebook 原始碼、設定 JSON 或 Client。若遇 401/403，請確認帳號已取得模型權限及 Token 有讀取 gated repository 的權限，更新 Secret 後，若先前的 Token 已存在環境變數，先執行 `os.environ.pop("HF_TOKEN", None)`，再重跑第 1、3 步（第 2 步已成功時無須重裝）。ngrok authtoken 只在第 7 步輸入，本機生成無須 ngrok。
3. 依序執行第 1–4 步完成初始化，再執行第 5、6 步。預設啟用 Basic Pitch、MuScriptor Medium（需 HF 權重存取權限）、BS-RoFormer、Demucs 四音軌及 Tsumugi / Piano Cover V2 / Perf2Score。`ENABLE_DEMUCS = True`、`ENABLE_PIANO_COVER = True`；如資源不足，可在第 1 步關閉對應功能，再執行第 2–4 步。Demucs 使用 `htdemucs_ft.yaml`；模型須通過下載及 smoke test 才回報可用。全部啟用會增加首次安裝、下載、磁碟及測試開銷，但不代表全部常駐 GPU。
4. 啟動測試使用 9 秒範例 WAV，檢查核心轉譜、PDF/SVG 與每個已安裝模型的實際輸出。失敗的選用模型不會被標為可用；若核心或全部轉錄模型都失敗，停止而不開 tunnel。`logs/` 和 `startup_report.json` 記錄結果。Basic Pitch 專用環境固定 `setuptools>=70,<82`，保留舊版 resampy 需要的 `pkg_resources`，且安裝後檢查 import；Separator 環境保留 `audioread>=3,<4` 與 import 檢查。Basic Pitch 權重隨套件安裝；MuScriptor、Audio Separator 與選用鋼琴改編主權重於獨立下載 Cell 預先快取。進階流程的其他依賴權重（例如 Tsumugi、SheetSage）仍可能在啟動測試時下載。兩個 Notebook 各自使用 `GPU_IDS = [0]` / `[0, 1]`。
5. 需要在自己電腦使用 Client 時才執行第 7、8 步，只將第 7 步印出的 `BASE_URL` 給小組成員（勿公開發佈）。本教學版無 API_KEY；任何取得 URL 的人都能提交任務及存取已知 job ID 的成果。勿上傳敏感錄音，課堂結束關閉 tunnel。ngrok authtoken 與 HF token 仍只由教師設定。離開平台會失去服務，不可將免費 Notebook 當永久網站。
6. 第 8 步從本機 `/schema` 取得實際 API 說明、端點、參數與模型可用性，並顯示 Client 的 BASE_URL 設定方式。不會自動提交生成工作，也不會重新安裝套件。若要驗證遠端生成，請在本機執行 Client。結束服務時停止 Notebook 執行環境；重新執行第 4 步會重啟本機服務，請先確認無使用中的工作。

### Notebook Cell 順序

| 步驟 | 用途 |
|---|---|
| 1. 共用參數設定 | GPU、模型與工作目錄 |
| 2. 安裝套件 | 包含選用進階模型的相依套件 |
| 3. 下載模型 | 呼叫內嵌 download.py，檢查快取、HF 權限及下載權重 |
| 4. 啟動模型服務 | 建立內部程式、範例、功能測試，啟動本機 FIFO API 與常駐模型 |
| 5. 生成設定 | 設定與 Client 一致的具名參數；評估時設定 `REFERENCE_FILE` |
| 6. 生成、預覽 | 透過本機 Client 執行工作，預覽 SVG、WAV、分析與簡譜 |
| 7. （選用）啟動 ngrok 與 FIFO 遠端 API | 將既有本機 API 公開，不重啟服務或模型 |
| 8. （選用）遠端 API 與 client 使用說明 | 顯示本機 API Schema、實際端點及 BASE_URL 設定說明 |

**一般操作：** 第 1–4 步執行一次，之後重複第 5、6 步即可。若只需在 Notebook 內生成，不用執行第 7、8 步。第 4 步已啟動內部 FIFO，故第 7 步只需建立 tunnel。模型是否重用由常駐策略和任務類型決定；切換 GPU 模型可能需要卸載與重新載入。第 3 步以內嵌壓縮資料 `DOWNLOAD_DATA` 還原 `runtime/download.py` 的同版本內容並執行下載流程；第 4 步以內嵌壓縮資料還原原本的服務模組，再呼叫 `startup.py` 啟動服務；仍是自含 Notebook，不需另外上傳原始碼或取得外部程式網址。`runtime/` 提供完整、可閱讀的同版本原始碼，內嵌 `DOWNLOAD_DATA` 與 `RUNTIME_DATA` 各為單行資料，不是模型權重，不需修改。若修改 `runtime/` 原始碼，Notebook 的內嵌資料也須重新打包才能生效。

採混合式載入，GPU 上同時最多保留一個常駐模型程序。模型權重仍使用硬碟快取；不需要每次重新下載或載入相同模型。

| 模型／設定 | Colab T4 × 1 | Kaggle T4 × 2 |
|---|---|---|
| Basic Pitch | CPU 常駐 | CPU 常駐 |
| MuScriptor | GPU 0 優先常駐 | GPU 0 常駐 |
| BS-RoFormer | GPU 0 按需載入，完成後釋放 | GPU 1 常駐 |
| Demucs | GPU 0 按需載入 | GPU 1 按需載入 |
| Tsumugi | GPU 0 按需載入 | GPU 0 按需載入 |
| Piano Cover V2 / Perf2Score | GPU 0 按需載入 | GPU 1 按需載入 |

`PRELOAD_MODELS=True` 會在本機 FIFO API 啟動時載入並 warm-up 已通過測試且設為常駐的模型，完成才會開放 ngrok。`KEEP_BASIC_PITCH_LOADED`、`KEEP_MUSCRIPTOR_LOADED`、`KEEP_SEPARATOR_LOADED` 可在共同參數格修改。單卡切換任務前會卸載先前 GPU 模型；完成後不立即重載原模型，下一次需要時再載入。雙卡各有獨立 FIFO，辨識和分離可並行。Tsumugi 的 smoke test 與正式轉錄皆使用 GPU 0。`/health` 新增 `gpu_waiting_by_id` 與 `gpu_model_assignment`，可檢視各 GPU 的佇列及任務分配。進階工作需先卸載對應 GPU 的常駐模型，不影響另一張 GPU。相同模型連續請求可重用模型程序；同一 GPU 不同模型並不共存。停止或重啟 API 時清理常駐程序；請先等待工作完成。

重複執行權重下載格會利用已下載快取。修改第 1 步的權重或模型安裝選項後，須重新執行相關安裝、下載與第 4 步。第 5 步僅切換已可用的模型或生成參數時，不須重跑第 1–4 步。服務可用性以 `/health` 實際回報為準。

## 2. 學生端：本機 Python（3.10+）

先解壓縮本 ZIP，在資料夾開啟終端機。

```bash
python -m pip install requests
```

打開 `06_MusicAI_client.py`，只修改最上方的 `BASE_URL`、`INPUT_FILE` 及需要的設定。其餘程式不用修改。沒有 API_KEY 或命令列參數。

```bash
python 06_MusicAI_client.py
```

不用安裝 torch、CUDA、FFmpeg、music21 或任何模型。程式自動提交、等待、下載並解壓至 `outputs/<job_id>/`。`preview.html` 與 `score.pdf` 是五線譜；`numbered_score.html` 可閱讀、列印或透過瀏覽器另存 PDF；`numbered_score.txt` 是簡化文字版。預設 `MODEL=None` 自動選擇可用的辨識模型，`SCORE_TYPE='both'`、`INSTRUMENT='piano'`、`DIFFICULTY='intermediate'`。

### 常見設定（只改參數）

| 用途 | 設定 |
|---|---|
| 單簧管／雙簧管／鋼琴 | `INSTRUMENT='clarinet_bb'` / `'oboe'` / `'piano'` |
| 生成簡譜 | `SCORE_TYPE='numbered'`；`OUTPUT_FORMATS=['html','txt']` |
| 生成五線譜 | `SCORE_TYPE='staff'`；`OUTPUT_FORMATS=['pdf','svg','html','musicxml','midi']` |
| 直接驗證移調 | `INPUT_FILE='samples/reference_melody.mid'`，`SOURCE_KEY='C major'` |
| C 大調轉 F 大調 | `TASK='transpose_key'`、`SOURCE_KEY='C major'`、`TARGET_KEY='F major'` |
| 超出音域的音符 | `RANGE_MODE='warn'`（保留並回報）或 `'octave'`（以八度調整；須人工檢查） |
| 人聲轉譜 | `SEPARATION='vocals'`、`SEPARATOR='roformer'` |
| 分離人聲／伴奏 | `TASK='separate_audio'`、`SEPARATOR='roformer'`、`SEPARATION='none'` |
| 分離鼓、貝斯、人聲、其他 | `TASK='separate_audio'`、`SEPARATOR='demucs'`；預設啟用，仍須通過測試 |
| 貝斯音軌轉譜 | `TASK='generate_score'`、`SEPARATION='bass'`；自動使用 Demucs |
| 原始辨識 | `TASK='transcribe_audio'`、`MODEL='basic_pitch'` 或 `'muscriptor'` |
| AI 鋼琴改編 | `TASK='generate_piano_cover'`、`SECONDS=8`；預設啟用，仍須通過測試 |
| 辨識評估 | `TASK='evaluate_transcription'`、`REFERENCE_FILE='samples/reference_melody.mid'`；輸入音檔或原始辨識 MIDI |
| 既有樂譜轉換／修正 | `INPUT_FILE` 指向 MIDI、MusicXML 或編輯後的 `notes.json`；`TASK='generate_score'` |

`OUTPUT_FORMATS=None` 為全部相關結果；指定 list 只保留該任務實際產生的格式。`html` 會保留五線譜所需 SVG，`model_metrics.json` 固定保留。簡譜列印請使用 HTML；`pdf` 指五線譜 PDF，不能用 `SCORE_TYPE='numbered'` 搭配只選 PDF。`SCORE_TYPE` 僅影響樂譜生成類任務，不影響原譜渲染或進階鋼琴改編。`SEPARATION` 用於辨識前選擇音軌；`separate_audio` 則輸出所有音軌。打擊樂不適用一般音高轉錄，Demucs 的 other 也不保證為單一樂器。分離後轉錄在同一 GPU 佇列依序執行，避免同卡同時載入；這類複合任務不使用常駐模型重用。

在 Flask 專題中可將 Client 另存為 `musicai_client.py`，使用 `MusicAIClient(url).submit(...)`、`.status(job_id)`、`.download(job_id)`；勿在 Flask 單一 HTTP request 內長時間阻塞等待。詳細 API 見 Reference Prompt。

## 3. 輸出與功能

| 功能 / task | 輸入 | 輸出 |
|---|---|---|
| `generate_score`（預設） | 音檔、MIDI、MusicXML、notes JSON | 原始轉錄 MIDI（音訊時）、notes JSON、score.mid / .musicxml / .pdf、score_001.svg 等、preview.html、numbered_score.txt / .html、analysis.json |
| `transcribe_audio` | 音檔 | transcription.mid、notes.json（含軌道、起訖秒數、實際音高） |
| `transpose_instrument` / `transpose_key` / `simplify_score` / `generate_numbered_score` | 同 generate_score | 同 generate_score；調整 instrument、target_key、semitones、difficulty 等參數 |
| `check_instrument_range` | 同 generate_score | analysis.json（超音域音符；選用八度調整）及 notes.json / 原始辨識 MIDI（如適用） |
| `analyze_audio` | 音檔 | analysis.json（BPM、節拍秒數、時長、調性估計） |
| `separate_audio` | 音檔 | RoFormer 人聲、伴奏 WAV；選用 Demucs 四軌 WAV |
| `generate_piano_cover` | 音檔 | 進階 Tsumugi transcription.mid / notes.json、cover.mid、Perf2Score MusicXML、PDF/SVG/HTML |
| `render_score` | MusicXML | 原譜 MusicXML、PDF/SVG/HTML |
| `evaluate_transcription` | 音檔或辨識 MIDI/JSON/MusicXML + reference | evaluation.json（note precision/recall/F1） |

支援 MP3、WAV、FLAC、M4A、OGG、MIDI、MusicXML（非壓縮）、notes JSON。單檔 50 MiB 上限。API 使用 multipart，工作佇列避免 HTTP 長時間推論連線；輸出由 job 隔離。每 GPU 一個 worker、CPU 一個 worker，主要模型由獨立常駐子程序重用，進階模型按需載入；同一工作依序執行，不使用 Tensor Parallel，也不把雙 T4 當一張 30 GB。服務終止時工作狀態不會持久化；不含自動清理、使用者帳號、正式多人部署或永久儲存，請在離開前下載成果。

## 4. 預估時間與驗收方式

沒有在真實 T4 環境量測，不能保證時間。首次下載 Python 環境、PyTorch、模型權重及啟動測試最耗時；網速、GPU 分配、模型選項、磁碟影響甚大。單卡與雙卡首次安裝均按相同流程依序進行，不會因雙卡自動減半。教學排程先預留 30–60 分鐘，進階鋼琴流程另預留至少 30–60 分鐘；下載慢或套件需要額外處理時可能更久。此為排課緩衝而非測速。實際以 `startup_report.json`、`/health` 的 `preload_seconds` 與 `/status` 的 `processing_seconds`、`queue_seconds`、`total_seconds` 為準。新增加載及 warm-up 會增加首次啟動時間，但降低重複請求的載入開銷。短音檔優先，先 9 秒或 15–30 秒再測整首歌曲。

免費 [Colab FAQ](https://research.google.com/colaboratory/intl/zh-TW/faq.html) 表示工作階段最多 12 小時，且限制隨可用性、閒置及使用情況變動；不保證外部 API 常駐。Kaggle [Notebooks 文件](https://www.kaggle.com/docs/notebooks) 說明 CPU/GPU session 12 小時執行上限（另受帳戶配額限制）。雙 GPU 適合同時處理兩件不同 GPU 任務，不代表一件工作加倍快。

每個成功工作附 `model_metrics.json`；`model_loading_seconds` 包含程序初始化及權重載入，重用時為 0；`model_reused` 表示有無沿用同一模型程序；`inference_seconds` 為常駐 adapter 的推論與輸出時間；`peak_torch_allocated_mib` 為該程序 PyTorch allocator 的峰值，不是整張 GPU 的峰值（不含 CUDA context、非 PyTorch allocations）。CPU 或進階工作不適用的細項可為 null 或不存在。`total_seconds` 為入列至完成的時間，不含上傳及本地下載時間。

## 5. 資料及授權

`samples/` 內 9 秒 WAV 為本教材程式合成，旋律原創、無外部錄音或音色庫；提供確切標準 MIDI 與三種樂器預期參考輸出供驗證，素材可自由複製與改作。詳見 `samples/LICENSE.md`。`expected_*` 是由正確 MIDI 轉換的參考資料（不是 AI 模型實測輸出），有 MIDI、MusicXML、簡譜及分析；PDF/SVG 由雲端 Verovio 渲染生成。實際真人演奏的公開授權檔案可依 `samples/公開授權素材.md` 下載；未將外部錄音重包進 ZIP。

## 6. 設計限制

- Basic Pitch/MuScriptor 是音樂轉錄，不保證逐音正確；MuScriptor 需接受 CC BY-NC 4.0 模型權重授權。Piano Cover V2 權重亦 CC BY-NC 4.0，與素材授權分開確認。Audio Separator 權重授權逐模型檢查，不能從程式授權推定權重可商用。
- 第一版以單一旋律為主；預設多音軌合併後的管樂譜採最高活動音高啟發式，並非精確主旋律分離，可透過 `track` 選擇特定軌道。RoFormer 分離人聲與伴奏；選用 Demucs 四音軌不等於任意樂器獨立分離。
- MusicXML 使用固定 BPM、拍號及量化網格，不能完整保留變速、複雜聲部、裝飾音、演奏法、跨聲部延音；鋼琴依 C4 分上下譜表，是簡單記譜，不代表最佳指法或鋼琴編曲。`beginner`/`intermediate`/`advanced` 分別以四分、八分、十六分音符為最小格，初階另取最高活動音，並非經音樂教師評定的演奏級數。
- 簡譜為首調數字音級＋八度＋拍數的文字與可列印 HTML 表格，非完整專業排版；用 MusicXML/MuseScore 修改樂譜，或編輯 `notes.json` 再提交。音域資料是一般參考範圍而不是初學者舒適音域。
- 進階 Tsumugi / Piano Cover 預設啟用，仍可手動關閉，使用官方 repo 的推論工作流程；上游鎖檔目前採 CUDA 13.0，實際需檢查 driver/T4 是否相容。此環境沒有 GPU、模型權重下載與所需網路，無法宣稱模型端到端已驗證。
- 新手順序：先用標準 MIDI 做移調驗證 → 9 秒合成音檔 → 13 秒授權錄音 → 較長錄音 → 複雜多聲部及選用進階模型。

## 官方資料來源（查證日：2026-12-07）

- [Basic Pitch 0.4.0](https://pypi.org/project/basic-pitch/0.4.0/) · [官方 GitHub](https://github.com/spotify/basic-pitch)
- [MuScriptor 0.4.0](https://pypi.org/project/muscriptor/0.4.0/) · [官方 GitHub](https://github.com/muscriptor/muscriptor) · [Medium 模型](https://huggingface.co/MuScriptor/muscriptor-medium)
- [Audio Separator 0.49.1](https://pypi.org/project/audio-separator/0.49.1/) · [官方 GitHub](https://github.com/nomadkaraoke/python-audio-separator)
- [Tsumugi](https://github.com/anime-song/tsumugi) · [Piano Cover V2](https://huggingface.co/anime-song/tsumugi-piano-cover-v2) · [原始程式](https://github.com/anime-song/tsumugi-piano-cover)
- [music21](https://www.music21.org/music21docs/) · [Verovio Python](https://book.verovio.org/installing-or-building-from-sources/python.html) · [mir_eval](https://mir-eval.readthedocs.io/latest/api/transcription.html)
- [Orchestral Library 音域與移調](https://orchestralibrary.com/reftables/rang.html) · [music21 instrument](https://www.music21.org/music21docs/moduleReference/moduleInstrument.html)

## 7. 對齊林同學需求書（第一版與後續）

第一版：單旋律 MP3/WAV → 音高及節奏 → 三種主要樂器、五線譜、移調、預覽下載。完整功能另提供簡譜、轉調、難度、音域、音符 JSON 編輯後重生、MIDI/MusicXML 匯入、模型比較及音符 F1；和弦候選僅比對同時發聲的完整三和弦，不能推論單旋律隱含和聲。教師提供本 API、測試素材與 Reference Prompt，學生自行開發 Flask 的條款同意、網頁上傳／預覽／下載、音符編輯、歷史、回饋及經授權的資料收集機制，不在此 ZIP 代做競賽網頁。

本版新增功能已完成本地 CPU 測試的範圍見 `驗證紀錄.md`。Demucs、實際模型推論、MusicXML 匯入及 Verovio PDF/SVG 仍須在完整 Colab/Kaggle 環境驗證；不宣稱已完成端到端 GPU 測試。

Demucs 模型支援依據：[audio-separator 0.49.1](https://pypi.org/project/audio-separator/0.49.1/)；[Demucs 官方文件](https://github.com/facebookresearch/demucs)。
