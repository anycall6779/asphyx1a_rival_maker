import os
import json
import time
import requests
import re
import xml.etree.ElementTree as ET
from bs4 import BeautifulSoup
import string
import random
import tkinter as tk
from tkinter import filedialog

# ================= [GUI 경로 설정 구간] =================
def pick_file_gui(title, file_ext, default_path):
    root = tk.Tk()
    root.withdraw()
    root.attributes('-topmost', True)
    start_dir = os.path.dirname(default_path) if os.path.exists(os.path.dirname(default_path)) else os.getcwd()
    print(f"[*] {title} 선택 창을 띄웁니다...")
    path = filedialog.askopenfilename(title=title, initialdir=start_dir, filetypes=file_ext)
    root.destroy()
    return path if path else default_path

DEFAULT_MUSIC_PATH = r"C:\Users\USER\Desktop\sdvx\contents\data\others\music_db.xml"
DEFAULT_CORE_PATH = r"C:\Users\USER\Desktop\sdvx\contents\savedata\core.db"
DEFAULT_SDVX_PATH = r"C:\Users\USER\Desktop\sdvx\contents\savedata\sdvx@asphyxia.db"

print("=== 파일 경로 설정 (GUI) ===")
MUSIC_DB_PATH = pick_file_gui("music_db.xml 선택", [("XML files", "*.xml")], DEFAULT_MUSIC_PATH)
CORE_DB_PATH = pick_file_gui("core.db 선택", [("Database files", "*.db")], DEFAULT_CORE_PATH)
SDVX_DB_PATH = pick_file_gui("sdvx@asphyxia.db 선택", [("Database files", "*.db")], DEFAULT_SDVX_PATH)

# ================= [설정 구간] =================
RANKING_URL = "https://vaddict.b35.jp/ranking_volforce.php"
URL_PARAMS = "&dv=127&dl=281474976710655&dd=1023&dm=127&dt=1&so=0&vv=7"
TARGET_COUNT = 30
# ===============================================

def normalize_title(title):
    if not title: return ""
    t = title.lower()
    t = re.sub(r'[\s\t\n]+', '', t) 
    t = re.sub(r'[!@#$%^&*(),.?":{}|<>\'"`~\[\]/\\-]', '', t)
    return t

def load_music_db():
    print(f"\n[*] Music DB 로딩 중...")
    if not os.path.exists(MUSIC_DB_PATH):
        print(f"[!] 오류: 파일 없음 -> {MUSIC_DB_PATH}")
        return {}, {}
    try:
        with open(MUSIC_DB_PATH, 'rb') as f:
            xml_content = f.read().decode('shift_jis', errors='ignore')
        root = ET.fromstring(xml_content)
        music_data = {}
        raw_map = {}
        for music in root.findall('music'):
            try:
                m_id = int(music.attrib['id'])
                info = music.find('info')
                available_diffs = set()
                difficulty = music.find('difficulty')
                if difficulty is not None:
                    if difficulty.find('novice') is not None: available_diffs.add(0)
                    if difficulty.find('advanced') is not None: available_diffs.add(1)
                    if difficulty.find('exhaust') is not None: available_diffs.add(2)
                    if difficulty.find('maximum') is not None: available_diffs.add(3)
                    if difficulty.find('infinite') is not None: available_diffs.add(4)
                
                if info is not None:
                    title = info.find('title_name').text.strip()
                    norm_title = normalize_title(title)
                    entry = {"id": m_id, "diffs": available_diffs}
                    raw_map[title] = entry
                    music_data[norm_title] = entry
                    ascii_node = info.find('ascii')
                    if ascii_node is not None and ascii_node.text:
                        music_data[normalize_title(ascii_node.text)] = entry
            except: continue
        print(f"[+] 총 {len(music_data)}곡 로드 완료.")
        return music_data, raw_map
    except Exception as e:
        print(f"[!] XML 파싱 실패: {e}")
        return {}, {}

def get_local_db_users():
    print(f"[*] core.db 유저 확인 중... (이 목록에 있는 유저만 처리합니다)")
    users = {} 
    if not os.path.exists(CORE_DB_PATH): return {}
    try:
        with open(CORE_DB_PATH, 'r', encoding='utf-8') as f:
            for line in f:
                try:
                    data = json.loads(line)
                    if data.get('__s') == 'profile':
                        name = data.get('name')
                        refid = data.get('__refid')
                        if name and refid: users[name] = refid
                except: continue
    except: pass
    print(f"[*] 로컬 DB 유저 수: {len(users)}명")
    return users

def get_closest_targets(limit, target_vf):
    print(f"[*] Vaddict 랭킹 분석 중... (목표 VF: {target_vf})")
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36",
        "Referer": "https://google.com",
    }
    candidates = []
    try:
        res = requests.get(RANKING_URL, headers=headers)
        res.raise_for_status()
        soup = BeautifulSoup(res.text, 'html.parser')
        rows = soup.find_all("tr")
        print(f"[*] 페이지에서 총 {len(rows)}개의 행을 분석합니다.")
        for row in rows:
            cols = row.find_all("td")
            if len(cols) >= 4 and "SV-" in cols[2].text:
                try:
                    vf_val = float(cols[3].text.strip())
                    link = cols[2].find('a')
                    if link and 'player_id=' in link.get('href', ''):
                        full_sv_id = link['href'].split('player_id=')[1]
                        raw_name = cols[1].text.strip()
                        if len(raw_name) > 8: raw_name = raw_name[:8]
                        candidates.append({"name": raw_name, "sv_id": full_sv_id, "vf": vf_val})
                except: continue
        candidates.sort(key=lambda x: abs(x["vf"] - target_vf))
        targets = []
        seen_names = set()
        for cand in candidates:
            if len(targets) >= limit: break
            if cand['name'] not in seen_names:
                seen_names.add(cand['name'])
                targets.append({"name": cand['name'], "sv_id": cand['sv_id']})
        print(f"[*] 랭킹에서 후보 {len(targets)}명 확보 완료.")
        return targets
    except Exception as e:
        print(f"[!] 랭킹 접속 실패: {e}")
        return []

def get_difficulty_code(diff_str):
    d = diff_str.upper()
    if "NOV" in d: return 0
    if "ADV" in d: return 1
    if "EXH" in d: return 2
    if "MXM" in d: return 3
    if any(x in d for x in ["INF", "GRV", "HVN", "VVD", "XCD", "ULT"]): return 4
    return -1

# [Grade 표준 계산식]
def get_grade(score):
    if score >= 9900000: return 10
    if score >= 9800000: return 9
    if score >= 9700000: return 8
    if score >= 9500000: return 7
    if score >= 9300000: return 6
    if score >= 9000000: return 5
    if score >= 8700000: return 4
    if score >= 8000000: return 3
    if score >= 7000000: return 2
    return 1 # D (0점 포함)

# [램프 표준 매핑]
def get_clear_type(lamp_text, score):
    t = lamp_text.upper().strip()
    
    # 0점이면 무조건 FAIL (DB ID: 1)
    if score <= 0: return 1

    # Vaddict 텍스트 분석
    if "PUC" in t or "PERFECT" in t: return 5
    if "UC" in t or "ULTIMATE" in t: return 4
    if any(x in t for x in ["MAXXIVE", "MX", "HARD", "EXC", "HAZARD"]): return 3
    if any(x in t for x in ["COMP", "C", "EX", "MXV", "CLEAR", "EFFECTIVE"]): return 2
    
    # 실패한 기록들 (Played, Crash, Fail)
    if any(x in t for x in ["FAIL", "CRASH", "PLAYED"]): return 1
    
    # 점수가 너무 낮으면(700만 미만) 강제 실패 처리
    if score < 7000000: return 1
    
    # [안전장치]
    if score >= 9000000: return 2
    return 1 # 기본값은 Played

def generate_id(length=16):
    return ''.join(random.choice(string.ascii_letters + string.digits) for _ in range(length))

def get_asphyxia_time():
    return {"$$date": int(time.time() * 1000)}

def check_profile_exists(db_path, refid):
    if not os.path.exists(db_path): return False
    try:
        with open(db_path, 'r', encoding='utf-8') as f:
            for line in f:
                if f'"__refid": "{refid}"' in line and '"collection": "profile"' in line: return True
    except: return False
    return False

def create_profile_entry(refid, name, sv_id_str):
    try: sv_id_num = int(sv_id_str.replace("SV-", "").replace("-", ""))
    except: sv_id_num = int("5" + "".join([str(random.randint(0, 9)) for _ in range(7)]))
    
    doc = {
        "pluginVer": 1, # 필수
        "collection": "profile", 
        "id": sv_id_num, 
        "name": name, 
        "nemsys": 1, "playCount": 0, "effCRight": 1, "effCLeft": 0, "appeal": 0, "akaname": 0, "blocks": 0, "packets": 0, "arsOption": 0, "drawAdjust": 0, "earlyLateDisp": 0, "gaugeOption": 0, "hiSpeed": 0, "laneSpeed": 0, "narrowDown": 0, "notesOption": 0, "blasterCount": 0, "blasterEnergy": 0, "extrackEnergy": 0, "bgm": 0, "subbg": 0, "stampA": 0, "stampB": 0, "sysBG": 0, "headphone": 0, "musicID": 0, "musicType": 0, "sortType": 0, "expPoint": 0, "mUserCnt": 0, "boothFrame": [0, 0, 0, 0, 0], "dayCount": 0, "todayCount": 0, "playchain": 0, "maxPlayChain": 0, "weekCount": 0, "weekPlayCount": 0, "weekChain": 0, "maxWeekChain": 0, "bplSupport": 0, "creatorItem": 0, 
        "__s": "plugins_profile", 
        "__refid": refid, 
        "_id": generate_id(), 
        "createdAt": get_asphyxia_time(), 
        "updatedAt": get_asphyxia_time()
    }
    return json.dumps(doc)

def scrape_user_scores(target, music_data, raw_map, db_users):
    name = target['name']
    sv_id = target['sv_id']
    if name not in db_users: return []
    target_refid = db_users[name]
    
    print(f"\n>>> [{name}] 점수 수집 시작... (ID: {sv_id})")
    db_lines = []
    
    if not check_profile_exists(SDVX_DB_PATH, target_refid):
        print(f"    [!] 프로필 데이터 누락 -> 자동 생성")
        db_lines.append(create_profile_entry(target_refid, name, sv_id))

    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36",
        "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,*/*;q=0.8",
        "Referer": RANKING_URL, 
        "Upgrade-Insecure-Requests": "1"
    }
    
    current_url = f"https://vaddict.b35.jp/user.php?player_id={sv_id}{URL_PARAMS}"
    
    try:
        res = requests.get(current_url, headers=headers, timeout=20)
        if res.status_code == 403:
            print(f"    [!] 403 Forbidden: 봇 차단됨. 잠시 대기합니다.")
            time.sleep(2)
            return []
        
        res.encoding = res.apparent_encoding
        soup = BeautifulSoup(res.text, 'html.parser')
        
        items = []
        div_items = soup.select('div.tracks')
        if div_items:
            items = div_items
        else:
            tr_items = soup.select('table tr') 
            items = [tr for tr in tr_items if tr.select_one('.music_name') or tr.select_one('.score')]

        if not items:
            print("    [!] 곡 데이터를 찾을 수 없습니다.")
            return []
        
        page_count = 0
        for item in items:
            try:
                title_div = item.select_one('.music_name')
                if not title_div: continue
                raw_title = title_div.get_text().replace('★', '').strip()
                
                diff_span = item.select_one('.dif')
                if not diff_span:
                    if "NOV" in item.text: diff_code = 0
                    elif "MXM" in item.text: diff_code = 3
                    else: continue
                else:
                    diff_code = get_difficulty_code(diff_span.get_text().strip())
                
                score_div = item.select_one('.score')
                if not score_div: continue
                score_text = score_div.get_text().strip().replace(',', '')
                if not score_text.isdigit(): continue
                score = int(score_text)

                # [해결] 0점이라도 수집하도록 Skip 로직 제거
                # if score <= 0: continue  <-- 삭제됨

                lamp_div = item.select_one('.clear_medal')
                lamp_text = lamp_div.get_text().strip() if lamp_div else "COMP"
                clear_val = get_clear_type(lamp_text, score)

                # 보정: 1000만점이면 무조건 PUC
                if score == 10000000: clear_val = 5
                
                matched = raw_map.get(raw_title) or music_data.get(normalize_title(raw_title))
                if matched:
                    if diff_code not in matched['diffs']: 
                        if diff_code == 4 and 3 in matched['diffs']: diff_code = 3
                        elif diff_code == 4 and 4 in matched['diffs']: pass
                        else: continue
                    
                    doc = {
                        "collection": "music", "mid": matched['id'], "type": diff_code,
                        "score": score, "exscore": 0, 
                        "clear": clear_val,
                        "grade": get_grade(score),
                        "buttonRate": 0, "longRate": 0, "volRate": 0,
                        "__s": "plugins_profile", "__refid": target_refid,
                        "_id": generate_id(), "createdAt": get_asphyxia_time(), "updatedAt": get_asphyxia_time()
                    }
                    db_lines.append(json.dumps(doc))
                    page_count += 1
            except: continue
        
        print(f"    -> 수집 완료: {page_count}곡")
        time.sleep(random.uniform(1.0, 2.0))
        
    except Exception as e:
        print(f"    [!] 접속 오류: {e}")

    return db_lines

def save_to_db(lines):
    if not lines:
        print("\n[!] 저장할 데이터가 없습니다.")
        return
    print(f"\n[*] 총 {len(lines)}개의 데이터를 DB에 기록합니다.")
    if input(">> 저장하시겠습니까? (y/n): ").lower() == 'y':
        try:
            with open(SDVX_DB_PATH, 'a', encoding='utf-8') as f:
                for line in lines: f.write(line + "\n")
            print("[+] 저장 완료! Asphyxia 서버를 재시작해주세요.")
        except Exception as e: print(f"[!] 저장 실패: {e}")

if __name__ == "__main__":
    print("=== 2. Input Score (Collect ALL: CRASH/0pts Included) ===")
    try:
        user_input = input(">> make_account에서 입력했던 VOLFORCE 수치를 입력하세요 (예: 19.5): ")
        target_vf = float(user_input)
        
        m_data, r_map = load_music_db()
        if m_data:
            db_users = get_local_db_users()
            candidates = get_closest_targets(TARGET_COUNT, target_vf)
            
            all_lines = []
            if db_users and candidates:
                for cand in candidates:
                    lines = scrape_user_scores(cand, m_data, r_map, db_users)
                    all_lines.extend(lines)
                save_to_db(all_lines)
            else:
                print("[!] 조건을 만족하는 유저를 찾지 못했습니다.")
    except ValueError:
        print("[!] 잘못된 입력입니다. 숫자를 입력해주세요.")