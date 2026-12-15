# Music AI Service 技術與樂理參考（給 Vibe Coding AI）

你要協助高中生完成 Flask 智慧樂譜網站。優先實現音檔上傳、樂器選擇、五線譜預覽、下載、移調與測試，不要求學生安裝 AI 模型。不自行發明 API 或樂理規則。先讀取 `06_MusicAI_client.py` 和 `樂器資訊.csv`，依服務 `/health` 實際可用功能決定 UI。伺服器 URL 可用環境變數 `MUSICAI_URL` 保存，不寫入公開前端、不記錄 ngrok/HF token。本教學版不使用 API_KEY；URL 只供授權小組短期使用。

## API 契約

所有請求可附 `ngrok-skip-browser-warning: true`；無 API_KEY。URL 是 ngrok base URL，不含 endpoint。

| Method | Path | 說明 |
|---|---|---|
| GET | `/health` | `status`、`gpu_ids`、`available`、`default_model`、各佇列長度、`resident_models`、`preload_seconds` |
| GET | `/models` | 可用模型、tasks、樂器 ID |
| GET | `/schema` | 實際 API 契約、參數、模型可用性及限制 |
| POST | `/generate` | multipart form `file`、`task`、`parameters`（JSON 字串）；評估時另外傳 `reference`，回傳 202 + `job_id` |
| GET | `/status/{job_id}` | `queued` / `running` / `succeeded` / `failed`，`gpu`、`queue_seconds`、`processing_seconds`、`total_seconds`、`files` 或 `error`；成功時可含 `model_loading_seconds`、`model_reused`、`inference_seconds`、`peak_torch_allocated_mib` |
| GET | `/download/{job_id}` | 成功後取得全部結果 ZIP |
| GET | `/result/{job_id}/{filename}` | 取得單一結果檔（檔名必須由 files 取得） |
| GET | `/log/{job_id}` | 查詢該工作最後的診斷 log |

API 不提供公開瀏覽器前端或跨站 CORS，勿將遠端 URL 公開到 JS。Flask 透過 Python requests / Client 呼叫，轉送必要的安全結果或下載。前端輪詢本地 Flask，不要讓上傳 request 長期阻塞。注意 400 參數錯誤、413 檔案過大、429 佇列已滿、503 模型不可用。檔案須為合法素材，限制 50 MiB。不要虛構進度百分比。

## Task / parameters

- `generate_score`：音檔 → 原始轉錄 → 量化、樂器適配、樂譜；或直接讀 MIDI/MusicXML/notes JSON。輸出 MusicXML、MIDI、PDF、SVG、HTML、文字／HTML 簡譜、analysis.json、notes.json、（音訊時）transcription.mid。
- `transcribe_audio`：只做音樂轉錄，保留軌道資訊。`model` 可為 `basic_pitch`（CPU）、`muscriptor`（GPU）、`tsumugi`（進階，需啟用）。省略時優先選擇已通過測試的 MuScriptor，否則 Basic Pitch 或 Tsumugi。
- `separate_audio`：預設 BS-RoFormer 人聲/伴奏；`separator=demucs` 可分出人聲、鼓、貝斯、其他，需 `available.demucs=true`；不能保證任意樂器個別分離。
- `generate_piano_cover`：進階 Tsumugi → SheetSage2 → Piano Cover V2 → Perf2Score。`seconds` 1–180，預設 60。僅在 `available.cover=true` 時提供；改編非原曲精確轉錄。
- `analyze_audio`：BPM 及節拍估計。非逐拍正解。`render_score`：原 MusicXML 排版。`evaluate_transcription`：提交音檔（先轉錄）或估計檔及正確參考檔。
- `transpose_instrument`、`transpose_key`、`simplify_score`、`generate_numbered_score` 共享 generate_score 的輸出流程。`check_instrument_range` 不渲染樂譜，只列出分析結果。

| Parameter | 型別 / 例子 | 意義 |
|---|---|---|
| instrument | `piano`, `clarinet_bb`, `oboe`, `flute`, `trumpet_bb`, `alto_sax_eb`, `horn_f` | 目標樂器，預設 piano |
| bpm | number，20–300 | 固定每分鐘四分音符拍數，省略用 MIDI tempo（Basic Pitch 預設可能只是 120） |
| meter | `4/4`, `3/4`, `6/8` | 分子 1–12，分母 4 或 8，省略用 MIDI 首拍號或 4/4 |
| source_key | `C major`, `A minor`, `Bb major` | 明確原調；否則依音高時值分布估計，不能保證正確 |
| target_key | `F major` | 同 mode 最短半音轉調；與非零 semitones 擇一 |
| semitones | integer −24…24 | 平移實際音高；不是樂器移調 |
| difficulty | `beginner`, `intermediate`, `advanced` | 量化格為 1、1/2、1/4 拍；初階取最高活動音，非正式難度分級 |
| track | integer，−1 或 0 起始軌道號 | −1 合併所有非打擊軌；其他指定 tracks[].track。管樂多聲部會取最高活動音 |

| score_type | `staff`, `numbered`, `both` | 樂譜形式；預設 both |
| separation | `none`, `vocals`, `instrumental`, `drums`, `bass`, `other` | 轉錄前選音軌；drums/bass/other 自動使用 Demucs；instrumental 使用 RoFormer |
| separator | `roformer`, `demucs` | 音軌分離模型；Demucs 必須啟用且可用 |
| range_mode | `warn`, `octave` | 音域警告或八度調整 |
| output_formats | null 或 list `pdf`, `svg`, `html`, `musicxml`, `midi`, `txt`, `json`, `wav` | 依任務篩選；html 保留必要 SVG；簡譜 HTML 可列印，PDF 為五線譜 |
| seconds | number 1–180 | 選用鋼琴改編長度 |

不要提供不存在的輸出格式（例如 MP3、PNG）。`generate_numbered_score` 強制 numbered；`render_score` 直接渲染現有 MusicXML；`generate_piano_cover` 是改編非原曲逐音轉錄。

## 樂理不可混淆

1. MIDI number 60 是實際音高 C4。頻率為 `440 * 2 ** ((midi-69)/12)` Hz。MIDI note 時間以秒表示，velocity 1–127；MusicXML 的 duration 以 divisions 為單位。
2. 移調樂器：`written_midi = concert_midi + concert_to_written`。Bb 單簧管書寫 D4（62）實際發聲 C4（60）。實際 C 大調旋律應顯示 D 大調（兩個升記號）；雙簧管與鋼琴保持 C 大調。MusicXML 必須宣告 written-to-concert chromatic=-2，diatonic=-1；匯出的 MIDI 仍為實際音高，不能重複升調。CSV 中的 MIDI Program 為 0-based，MusicXML 為 1-based。
3. 轉調整首曲子：將實際音高和調號一起移動；例如 C 大調轉 F 大調可 +5 半音。將 C major 變 C minor 需重新和聲化，不能靠整體半音平移。
4. 音域以**記譜音高**與 CSV 比對；超範圍回報，可選 octave 進行八度調整，不靜默刪除或截斷；學生可以改調、換樂器、手動改譜。一般樂器音域與初學者舒適音域不同。
5. BPM 是速度，拍號是小節組織方式。4/4 每小節四個四分音符；6/8 每小節六個八分音符。服務固定 tempo 與 meter 量化，只是初版；不將估計值標示成真實值。允許使用者修正。
6. 首調數字譜：主音=1，休止=0，數字音級不是 MIDI number；本服務採文字拍數與八度格式，提供可列印 HTML，不宣稱專業簡譜符號排版。五線譜以 MusicXML 為可編輯原件。
7. 鋼琴簡單雙譜表使用 C4 分手；若需要正式鋼琴改編，使用進階 Piano Cover V2。多聲部的連音與跨手處理仍須人工檢查。
8. 校驗音符時使用原始 `transcription.mid` 對比正確參考 MIDI，避免把轉調後的樂譜當辨識真值。mir_eval 預設 onset 50 ms、pitch 50 cents；包含 offset 時 tolerance 為 max(50ms, 20% duration)。F1 不是演奏難度分數。報告需包含實測資料、模型版本、設定及處理時間。

## notes.json 格式

```json
{"bpm": 120, "meter": "4/4", "pitch_convention": "concert MIDI", "tracks": [{"track": 0, "program": 71, "name": "Clarinet", "is_drum": false, "notes": [{"start": 0.0, "end": 0.5, "pitch": 60, "velocity": 90}]}]}
```

使用者修正辨識錯誤可修改 JSON 後重新 `generate_score`；匯入 MusicXML 可透過 MuseScore 修改。不要要求 LLM 直接臆造音訊所含音符、BPM 或和弦。無模型或輸出為空時回報失敗；不以測試 MIDI 假冒模型推論。

## UI 最小可行版本

條款同意、檔案上傳、樂器下拉（至少鋼琴、降B單簧管、雙簧管）、模型選擇（預設自動）、BPM/拍號/原調（進階參數可摺疊）、難度、五線譜／簡譜選擇、任務狀態、PDF/SVG 預覽、MIDI/MusicXML/PDF/全部 ZIP 下載。多音軌與進階鋼琴功能另外顯示。避免把不可信的上傳 HTML 或任意 SVG 直接嵌入未隔離的頁面。以 `preview.html` 或受控來源 SVG 顯示生成譜，不直接信任使用者上傳的 HTML。初版可從瀏覽器預覽 PDF 並下載 MusicXML 至 MuseScore 編輯，簡譜可預覽 numbered_score.html 或列印。後續提供音符 start/end/pitch/velocity 編輯表格，重新提交 notes.json 產生新版樂譜；明確同意後才保存音檔與參考樂譜，設計刪除及回饋機制，不將上傳檔案自動當訓練資料。由學生完成 Flask 頁面、條款、歷史及回饋；教師教材提供模型與 API。

## 資料來源與授權

- https://orchestralibrary.com/reftables/rang.html （一般演奏音域及移調，資料可能因樂器而異）
- https://www.music21.org/music21docs/moduleReference/moduleInstrument.html （instrument 類別與移調）
- https://www.w3.org/2021/06/musicxml40/ （MusicXML 4.0）
- https://book.verovio.org/installing-or-building-from-sources/python.html （譜面渲染）
- https://mir-eval.readthedocs.io/latest/api/transcription.html （AMT metrics）
- 模型相關資料見 README。只允許自有或獲授權音樂；MuScriptor 和 Piano Cover V2 權重 CC BY-NC 4.0，商業用途需要另外授權；其他模型逐一確認。
