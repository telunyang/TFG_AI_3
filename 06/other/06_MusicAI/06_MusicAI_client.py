import json
import time
import zipfile
from pathlib import Path
import requests

'''
## TASK：工作類型（單選）

| 參數值 | 中文說明 | 功能 |
|---|---|---|
| `generate_score` | 生成樂譜 | 將音樂轉為樂譜 |
| `transcribe_audio` | 音樂轉錄 | 辨識音高、節奏及音符 |
| `separate_audio` | 音軌分離 | 分離人聲、伴奏或其他音軌 |
| `transpose_instrument` | 樂器移調 | 轉換成適合指定樂器的樂譜 |
| `transpose_key` | 音樂轉調 | 將音樂轉換為指定調性 |
| `simplify_score` | 簡化樂譜 | 降低樂譜演奏難度 |
| `generate_numbered_score` | 生成簡譜 | 產生數字簡譜 |
| `check_instrument_range` | 樂器音域檢查 | 檢查音符是否超出樂器音域 |
| `analyze_audio` | 音樂分析 | 分析速度、調性、節奏等 |
| `render_score` | 樂譜渲染 | 將音符資料轉為可閱讀的樂譜 |
| `generate_piano_cover` | AI 鋼琴改編 | 將音樂改編為鋼琴演奏版本 |
| `evaluate_transcription` | 辨識評估 | 比較 AI 辨識結果與標準答案 |
'''

'''
情境 A：將音樂轉為鋼琴樂譜
TASK = 'generate_score'
MODEL = 'muscriptor'
SCORE_TYPE = 'both'
INSTRUMENT = 'piano'
DIFFICULTY = 'intermediate'
SEPARATION = 'none'
OUTPUT_FORMATS = None


情境 B：將歌手演唱的旋律轉為單簧管樂譜
TASK = 'generate_score'
MODEL = 'muscriptor'
SCORE_TYPE = 'staff'
INSTRUMENT = 'clarinet_bb'
DIFFICULTY = 'beginner'
SEPARATION = 'vocals'
SEPARATOR = 'roformer'
RANGE_MODE = 'octave'
OUTPUT_FORMATS = ['pdf', 'musicxml', 'midi']


情境 C：將貝斯音軌轉為五線譜
TASK = 'generate_score'
MODEL = 'basic_pitch'
SCORE_TYPE = 'staff'
INSTRUMENT = 'piano'
SEPARATION = 'bass'
SEPARATOR = 'demucs'
OUTPUT_FORMATS = ['pdf', 'midi']


情境 D：生成 AI 鋼琴改編樂譜
TASK = 'generate_piano_cover'
SCORE_TYPE = 'both'
INSTRUMENT = 'piano'
SECONDS = 60
OUTPUT_FORMATS = None


情境 E：比較不同 AI 模型的辨識準確度
TASK = 'evaluate_transcription'
MODEL = 'muscriptor'
REFERENCE_FILE = 'reference.mid'
OUTPUT_FORMATS = ['json']
'''

# 遠端 API 網址。
BASE_URL = 'https://xxxx.ngrok-free.app'

# 輸入檔案：mp3 / wav / m4a / flac / ogg / mid / midi / musicxml / xml / json。
INPUT_FILE = 'samples/demo_melody.wav'

# 工作：generate_score / transcribe_audio / separate_audio / transpose_instrument / transpose_key / simplify_score / generate_numbered_score / check_instrument_range / analyze_audio / render_score / generate_piano_cover / evaluate_transcription。
TASK = 'generate_score'

# 辨識模型：None（自動）/ basic_pitch / muscriptor / tsumugi。
MODEL = 'muscriptor'

# 樂譜形式：staff / numbered / both。
SCORE_TYPE = 'both'

# 樂器：piano / clarinet_bb / oboe / flute / trumpet_bb / alto_sax_eb / horn_f。
INSTRUMENT = 'piano'

# 難度：beginner / intermediate / advanced。
DIFFICULTY = 'intermediate'

# 分離音軌：none / vocals / instrumental / drums / bass / other；後三項需啟用 Demucs。
SEPARATION = 'none'

# 分離模型：roformer / demucs（四音軌）。
SEPARATOR = 'roformer'

# 音域處理：warn（提示）/ octave（以八度調整）。
RANGE_MODE = 'warn'

# 速度：None 或 20–300 BPM。
BPM = None

# 拍號：None / 2/4 / 3/4 / 4/4 / 6/8 等。
METER = None

# 原始調性：None / C major / A minor 等。
SOURCE_KEY = None

# 目標調性：None / F major / D minor 等；須維持原本大小調。
TARGET_KEY = None

# 額外移調：-24 至 24 個半音；與 TARGET_KEY 擇一。
SEMITONES = 0

# 音軌：-1（合併）或指定 0 以上的軌道編號。
TRACK = -1

# 鋼琴改編長度：1–180 秒。
SECONDS = 60

# 評估用標準答案 MIDI / MusicXML / notes JSON，其他任務為 None。
REFERENCE_FILE = None

# 輸出格式：None（全部）或 pdf / svg / html / musicxml / midi / txt / json / wav 的 list。
OUTPUT_FORMATS = None

# 輸出資料夾。
OUTPUT_DIR = 'outputs'

class MusicAIClient:
    def __init__(self,base_url=BASE_URL):
        if not base_url.startswith(('https://','http://')):
            raise ValueError('Paste the notebook URL into BASE_URL.')
        self.url = base_url.rstrip('/')
        self.headers = {'ngrok-skip-browser-warning':'true'}
    def request(self,method,path,**kwargs):
        response = requests.request(method,self.url+path,headers=self.headers,timeout=(15,120),**kwargs)
        if not response.ok:
            raise requests.HTTPError(f"{response.status_code}: {response.text}", response=response)
        return response
    def health(self):
        return self.request('GET','/health').json()
    def schema(self):
        return self.request('GET','/schema').json()
    def models(self):
        return self.request('GET','/models').json()
    def submit(self,file,task='generate_score',reference=None,**parameters):
        from contextlib import ExitStack
        with ExitStack() as stack:
            files = {'file':stack.enter_context(Path(file).open('rb'))}
            if reference:
                files['reference'] = stack.enter_context(Path(reference).open('rb'))
            return self.request('POST','/generate',files=files,data={'task':task,'parameters':json.dumps(parameters)}).json()['job_id']
    def status(self,job_id):
        return self.request('GET',f'/status/{job_id}').json()
    def wait(self,job_id,poll=3):
        old = None
        while True:
            info = self.status(job_id)
            if info['status']!=old:
                print(job_id,info['status'],flush=True)
                old = info['status']
            if old=='succeeded':
                return info
            if old=='failed':
                try:
                    log = self.request('GET',f'/log/{job_id}').json()['log']
                except requests.RequestException:
                    log = ''
                raise RuntimeError(f"{info.get('error')}\n{log}")
            time.sleep(poll)
    def download(self,job_id,output_dir='outputs'):
        dest = Path(output_dir)/job_id
        dest.mkdir(parents=True,exist_ok=True)
        archive = dest/'result.zip'
        with self.request('GET',f'/download/{job_id}',stream=True) as response, archive.open('wb') as f:
            for chunk in response.iter_content(1024*1024):
                f.write(chunk)
        with zipfile.ZipFile(archive) as z:
            for member in z.infolist():
                if not (dest/member.filename).resolve().is_relative_to(dest.resolve()):
                    raise ValueError('Unsafe result ZIP path.')
            z.extractall(dest)
        return dest
    def generate(self,file,task='generate_score',output_dir='outputs',reference=None,**parameters):
        job = self.submit(file,task,reference,**parameters)
        info = self.wait(job)
        print(json.dumps(info,ensure_ascii=False,indent=2))
        return self.download(job,output_dir)
if __name__=='__main__':
    PARAMETERS = {
        'model': MODEL, 'score_type': SCORE_TYPE, 'instrument': INSTRUMENT,
        'difficulty': DIFFICULTY, 'separation': SEPARATION, 'separator': SEPARATOR,
        'range_mode': RANGE_MODE, 'bpm': BPM, 'meter': METER,
        'source_key': SOURCE_KEY, 'target_key': TARGET_KEY, 'semitones': SEMITONES,
        'track': TRACK, 'seconds': SECONDS, 'output_formats': OUTPUT_FORMATS
    }
    PARAMETERS = {k: v for k, v in PARAMETERS.items() if v is not None}
    client = MusicAIClient(BASE_URL)
    print('Saved:', client.generate(INPUT_FILE, TASK, OUTPUT_DIR, REFERENCE_FILE, **PARAMETERS).resolve())
