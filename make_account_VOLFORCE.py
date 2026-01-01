import json
import random
import time
import secrets
import requests
import os
from bs4 import BeautifulSoup
import tkinter as tk
from tkinter import filedialog, simpledialog
import shutil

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

DEFAULT_CORE_PATH = r"C:\Users\USER\Desktop\sdvx\contents\savedata\core.db"
DEFAULT_SDVX_PATH = r"C:\Users\USER\Desktop\sdvx\contents\savedata\sdvx@asphyxia.db"

print("=== 파일 경로 설정 (GUI) ===")
CORE_DB_PATH = pick_file_gui("core.db 선택", [("Database files", "*.db"), ("All files", "*.*")], DEFAULT_CORE_PATH)
SDVX_DB_PATH = pick_file_gui("sdvx@asphyxia.db 선택", [("Database files", "*.db"), ("All files", "*.*")], DEFAULT_SDVX_PATH)

TARGET_URL = "https://vaddict.b35.jp/ranking_volforce.php"
MAX_RIVALS = 14
# ===============================================

def get_current_timestamp():
    return {"$$date": int(time.time() * 1000)}

def generate_hex_id(length=16):
    return secrets.token_hex(length // 2).upper()

def generate_numeric_string(length=16):
    return "".join([str(random.randint(0, 9)) for _ in range(length)])

def generate_sv_id():
    return int("5" + "".join([str(random.randint(0, 9)) for _ in range(7)]))

# [추가] 현재 DB에 존재하는 메인 계정 스캔 함수
def select_main_account():
    profiles = {}
    if not os.path.exists(SDVX_DB_PATH): return None

    try:
        with open(SDVX_DB_PATH, 'r', encoding='utf-8') as f:
            for line in f:
                try:
                    data = json.loads(line)
                    if data.get('collection') == 'profile':
                        name = data.get('name', 'Unknown')
                        refid = data.get('__refid')
                        if refid:
                            profiles[refid] = name
                except: continue
    except: return None

    if not profiles:
        print("[!] DB에 프로필이 하나도 없습니다. 먼저 게임을 실행하거나 더미 계정을 만드세요.")
        return None

    # 계정이 1개면 자동 선택
    if len(profiles) == 1:
        refid = list(profiles.keys())[0]
        name = list(profiles.values())[0]
        print(f"[*] 메인 계정 자동 선택: {name} ({refid})")
        return refid

    # 계정이 여러 개면 선택
    print("\n[?] 라이벌을 추가할 '본계정'을 선택하세요:")
    p_list = list(profiles.items())
    for idx, (rid, nm) in enumerate(p_list):
        print(f"    [{idx+1}] {nm} (ID: {rid})")
    
    while True:
        try:
            sel = int(input(">> 번호 입력: ")) - 1
            if 0 <= sel < len(p_list):
                selected_refid = p_list[sel][0]
                print(f"[*] 선택됨: {p_list[sel][1]}")
                return selected_refid
        except ValueError: pass
        print("[!] 올바른 번호를 입력하세요.")

def scrape_closest_players(target_vf, limit):
    print(f"[*] Vaddict 랭킹 페이지 접속 중... ({TARGET_URL})")
    
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36",
    }
    
    try:
        res = requests.get(TARGET_URL, headers=headers)
        res.raise_for_status()
        
        soup = BeautifulSoup(res.text, 'html.parser')
        candidates = []
        rows = soup.find_all("tr")
        print(f"[*] 페이지에서 총 {len(rows)}개의 행을 분석합니다.")

        for row in rows:
            cols = row.find_all("td")
            if len(cols) >= 4:
                id_text = cols[2].text.strip()
                if "SV-" in id_text:
                    raw_name = cols[1].text.strip()
                    try:
                        vf_val = float(cols[3].text.strip())
                    except: continue 

                    safe_name = raw_name[:8] if len(raw_name) > 8 else raw_name
                    if safe_name:
                        candidates.append({"name": safe_name, "vf": vf_val})

        candidates.sort(key=lambda x: abs(x["vf"] - target_vf))
        
        selected_players = []
        seen_names = set()

        for cand in candidates:
            if len(selected_players) >= limit: break
            if cand["name"] not in seen_names:
                selected_players.append(cand["name"])
                seen_names.add(cand["name"])

        print(f"[+] 목표 VF({target_vf}) 근처 상위 {len(selected_players)}명의 이름을 확보했습니다.")
        return selected_players
        
    except Exception as e:
        print(f"[!] 스크래핑/분석 오류: {e}")
        return []

def create_db_entries(player_names, my_refid):
    new_core = []
    new_sdvx = []
    print(f"\n[*] DB 데이터 생성 시작 (PIN: 9999)...")
    
    for name in player_names:
        new_refid = generate_hex_id(16)
        access_code = generate_numeric_string(16)
        cid_random = generate_hex_id(16)
        sv_id = generate_sv_id()
        m_ids = [generate_hex_id(16) for _ in range(4)]
        ts = get_current_timestamp()

        # 1. Core DB: 라이벌 계정 생성
        card = {"__s": "card", "__refid": new_refid, "print": access_code, "cid": cid_random, "_id": m_ids[0], "createdAt": ts, "updatedAt": ts}
        profile = {"__s": "profile", "__refid": new_refid, "pin": "9999", "name": name, "models": ["KFC"], "_id": m_ids[1], "createdAt": ts, "updatedAt": ts}
        
        # 2. SDVX DB: 라이벌 프로필 생성 (pluginVer: 1 필수)
        sdvx_prof = {
            "pluginVer": 1, "collection": "profile", "id": sv_id, "name": name, "nemsys": 1, "playCount": 0, "effCRight": 1, 
            "__s": "plugins_profile", "__refid": new_refid, "_id": m_ids[2], "createdAt": ts, "updatedAt": ts,
            "appeal":0,"akaname":0,"blocks":0,"packets":0,"arsOption":0,"drawAdjust":0,"earlyLateDisp":0,"effCLeft":0,"gaugeOption":0,"hiSpeed":0,"laneSpeed":0,"narrowDown":0,"notesOption":0,"blasterCount":0,"blasterEnergy":0,"extrackEnergy":0,"bgm":0,"subbg":0,"stampA":0,"stampB":0,"sysBG":0,"headphone":0,"musicID":0,"musicType":0,"sortType":0,"expPoint":0,"mUserCnt":0,"boothFrame":[0,0,0,0,0],"dayCount":0,"todayCount":0,"playchain":0,"maxPlayChain":0,"weekCount":0,"weekPlayCount":0,"weekChain":0,"maxWeekChain":0,"bplSupport":0,"creatorItem":0
        }

        # 3. Rival 데이터: 내 계정(my_refid)에 라이벌로 등록
        rival = {
            "collection": "rival", "sdvxID": sv_id, "refid": new_refid, "name": name, "mutual": False, 
            "__s": "plugins_profile", "__refid": my_refid, "_id": m_ids[3], "createdAt": ts, "updatedAt": ts
        }

        new_core.append(json.dumps(card))
        new_core.append(json.dumps(profile))
        new_sdvx.append(json.dumps(sdvx_prof))
        new_sdvx.append(json.dumps(rival))
        print(f"  - [생성 준비] {name}")

    return new_core, new_sdvx

def save_files(core_lines, sdvx_lines):
    if not os.path.exists(CORE_DB_PATH):
        print(f"[!] 오류: 경로를 찾을 수 없습니다 -> {CORE_DB_PATH}")
        return

    if input("\n>> 위 계정들을 DB에 저장하시겠습니까? (y/n): ").lower() == 'y':
        # [백업]
        print("[*] 데이터 보호를 위해 현재 DB 파일들을 백업합니다...")
        try:
            timestamp = int(time.time())
            if os.path.exists(CORE_DB_PATH):
                shutil.copy(CORE_DB_PATH, f"{CORE_DB_PATH}.{timestamp}.bak")
            if os.path.exists(SDVX_DB_PATH):
                shutil.copy(SDVX_DB_PATH, f"{SDVX_DB_PATH}.{timestamp}.bak")
        except Exception as e:
            print(f"[!] 백업 실패: {e}")
            if input(">> 백업 없이 진행하시겠습니까? (y/n): ").lower() != 'y': return

        # [저장]
        try:
            with open(CORE_DB_PATH, 'a', encoding='utf-8') as f:
                for l in core_lines: f.write(l + "\n")
            with open(SDVX_DB_PATH, 'a', encoding='utf-8') as f:
                for l in sdvx_lines: f.write(l + "\n")
            print("[+] 저장 완료! 서버를 재시작하세요.")
        except Exception as e:
            print(f"[!] 저장 실패: {e}")

if __name__ == "__main__":
    print("=== Make Account Online (Final: Auto-Detect Main User) ===")
    
    # 1. 메인 계정 선택 (하드코딩 제거됨)
    my_refid = select_main_account()
    
    if my_refid:
        try:
            user_input = input(">> 원하는 VOLFORCE 수치를 입력하세요 (예: 19.5): ")
            target_vf = float(user_input)
            
            names = scrape_closest_players(target_vf, MAX_RIVALS)
            
            if names:
                # 선택된 my_refid를 전달
                c_data, s_data = create_db_entries(names, my_refid)
                save_files(c_data, s_data)
            else:
                print("[!] 조건에 맞는 플레이어를 찾지 못했습니다.")
        except ValueError:
            print("[!] 유효한 숫자를 입력해주세요.")