import json
import os
import shutil
import tkinter as tk
from tkinter import filedialog, messagebox, ttk

# ================= [설정] =================
DEFAULT_CORE_PATH = r"C:\Users\USER\Desktop\sdvx\contents\savedata\core.db"
DEFAULT_SDVX_PATH = r"C:\Users\USER\Desktop\sdvx\contents\savedata\sdvx@asphyxia.db"

class RollbackApp:
    def __init__(self):
        self.root = tk.Tk()
        self.root.title("SDVX Save Manager (Main Keeper)")
        self.root.geometry("600x750")
        
        self.core_path = ""
        self.sdvx_path = ""
        self.user_map = {} # {refid: name}
        self.selected_refid = tk.StringVar() # 남길 계정의 RefID

        self.setup_ui()

    def setup_ui(self):
        # 1. 경고 문구
        tk.Label(self.root, text="[필독] 반드시 Asphyxia 서버(검은창)를 끄고 사용하세요!", fg="red", font=("Arial", 11, "bold")).pack(pady=5)

        # 2. 파일 선택 영역 (현재 적용된 DB)
        frame_file = tk.LabelFrame(self.root, text="현재 적용 중인 데이터베이스 파일 (덮어씌워질 대상)", padx=10, pady=10)
        frame_file.pack(fill="x", padx=10, pady=5)

        self.btn_core = tk.Button(frame_file, text="Target core.db 선택", command=self.load_core_db)
        self.btn_core.pack(fill="x", pady=2)
        self.lbl_core = tk.Label(frame_file, text="...", fg="gray", font=("Arial", 8))
        self.lbl_core.pack(anchor="w")

        self.btn_sdvx = tk.Button(frame_file, text="Target sdvx@asphyxia.db 선택", command=self.load_sdvx_db)
        self.btn_sdvx.pack(fill="x", pady=2)
        self.lbl_sdvx = tk.Label(frame_file, text="...", fg="gray", font=("Arial", 8))
        self.lbl_sdvx.pack(anchor="w")

        # 3. 순정 복구 (직접 파일 선택)
        frame_restore = tk.LabelFrame(self.root, text="백업 파일로 복원 (파일 직접 선택)", padx=10, pady=10)
        frame_restore.pack(fill="x", padx=10, pady=5)
        
        # [수정됨] 버튼 텍스트 변경
        btn_restore = tk.Button(frame_restore, text="📂 백업 파일 선택하여 복구하기 (확장자 무관)", command=self.restore_from_backup, bg="#4CAF50", fg="white")
        btn_restore.pack(fill="x")
        tk.Label(frame_restore, text="* 선택한 백업 파일로 현재 DB를 덮어씌웁니다.", fg="gray", font=("Arial", 8)).pack()

        # 4. 유저 목록 영역
        frame_list = tk.LabelFrame(self.root, text="살려둘 '메인 계정'을 선택하세요 (나머지는 삭제됨)", padx=10, pady=10)
        frame_list.pack(fill="both", expand=True, padx=10, pady=5)

        self.canvas = tk.Canvas(frame_list)
        self.scrollbar = ttk.Scrollbar(frame_list, orient="vertical", command=self.canvas.yview)
        self.scrollable_frame = ttk.Frame(self.canvas)

        self.scrollable_frame.bind("<Configure>", lambda e: self.canvas.configure(scrollregion=self.canvas.bbox("all")))
        self.canvas.create_window((0, 0), window=self.scrollable_frame, anchor="nw")
        self.canvas.configure(yscrollcommand=self.scrollbar.set)

        self.canvas.pack(side="left", fill="both", expand=True)
        self.scrollbar.pack(side="right", fill="y")

        # 5. 실행 버튼
        self.btn_run = tk.Button(self.root, text="선택한 계정 외 '전부 삭제' 실행", command=self.run_keep_main, bg="firebrick", fg="white", font=("Arial", 12, "bold"))
        self.btn_run.pack(fill="x", padx=10, pady=10)
        self.btn_run["state"] = "disabled"

        # 자동 경로 로드
        if os.path.exists(DEFAULT_CORE_PATH):
            self.core_path = DEFAULT_CORE_PATH
            self.lbl_core.config(text=self.core_path, fg="blue")
        if os.path.exists(DEFAULT_SDVX_PATH):
            self.sdvx_path = DEFAULT_SDVX_PATH
            self.lbl_sdvx.config(text=self.sdvx_path, fg="blue")
        
        if self.sdvx_path:
            self.refresh_user_list()

    def load_core_db(self):
        path = filedialog.askopenfilename(filetypes=[("Database", "*.db"), ("All files", "*.*")])
        if path:
            self.core_path = path
            self.lbl_core.config(text=path, fg="blue")

    def load_sdvx_db(self):
        path = filedialog.askopenfilename(filetypes=[("Database", "*.db"), ("All files", "*.*")])
        if path:
            self.sdvx_path = path
            self.lbl_sdvx.config(text=path, fg="blue")
            self.refresh_user_list()

    def refresh_user_list(self):
        """sdvx@asphyxia.db에서 닉네임 로드"""
        for widget in self.scrollable_frame.winfo_children(): widget.destroy()
        self.user_map = {}
        
        if not os.path.exists(self.sdvx_path): return

        try:
            with open(self.sdvx_path, 'r', encoding='utf-8') as f:
                for line in f:
                    try:
                        data = json.loads(line)
                        if data.get('collection') == 'profile':
                            name = data.get('name', 'NoName')
                            refid = data.get('__refid', '').strip()
                            if name and refid:
                                self.user_map[refid] = name
                    except: continue
            
            if not self.user_map:
                tk.Label(self.scrollable_frame, text="프로필 데이터를 찾을 수 없습니다.").pack()
            else:
                for refid, name in self.user_map.items():
                    rb = tk.Radiobutton(self.scrollable_frame, text=f"{name} (ID: ...{refid[-4:]})", variable=self.selected_refid, value=refid, anchor='w')
                    rb.pack(fill='x', padx=5, pady=2)
            
            self.btn_run["state"] = "normal"

        except Exception as e:
            messagebox.showerror("오류", f"DB 읽기 실패: {e}")

    def check_file_lock(self, filepath):
        """파일이 사용 중인지(서버가 켜져 있는지) 확인"""
        if not os.path.exists(filepath): return True
        try:
            os.rename(filepath, filepath) # 이름 변경 시도
            return True
        except OSError:
            return False

    def restore_from_backup(self):
        """[수정됨] 사용자가 직접 파일을 선택하여 복구"""
        
        # 0. 현재 대상 경로가 설정되었는지 확인
        if not self.core_path or not self.sdvx_path:
            messagebox.showerror("설정 오류", "먼저 상단의 'Target' 파일 경로들이 올바르게 잡혀있는지 확인해주세요.")
            return

        # 1. 서버 실행 감지
        if not self.check_file_lock(self.sdvx_path) or not self.check_file_lock(self.core_path):
             messagebox.showerror("서버 실행 중!", "Asphyxia 서버가 켜져 있어서 파일을 덮어쓸 수 없습니다.\n서버를 끄고 다시 시도하세요.")
             return

        # 2. 백업 파일 선택 (Core)
        # 요청사항: "롤백전의 core.db를 선택해주세요"
        backup_core = filedialog.askopenfilename(
            title="롤백 전의 core.db를 선택해주세요",
            filetypes=[("All Files", "*.*"), ("Database", "*.db*")]
        )
        if not backup_core: return # 취소 누름

        # 3. 백업 파일 선택 (SDVX)
        # 요청사항: "롤백하기전의 sdvx@asphyxia.db를 선택해주세요"
        backup_sdvx = filedialog.askopenfilename(
            title="롤백 전의 sdvx@asphyxia.db를 선택해주세요",
            filetypes=[("All Files", "*.*"), ("Database", "*.db*")]
        )
        if not backup_sdvx: return # 취소 누름

        # 4. 실행 확인
        if messagebox.askyesno("복구 확인", "선택한 파일들로 현재 데이터를 덮어씌우시겠습니까?\n이 작업은 되돌릴 수 없습니다."):
            try:
                shutil.copy(backup_core, self.core_path)
                shutil.copy(backup_sdvx, self.sdvx_path)
                messagebox.showinfo("복구 완료", "성공적으로 복구되었습니다.\n서버를 켜셔도 됩니다.")
                self.refresh_user_list()
            except Exception as e:
                messagebox.showerror("실패", f"복구 중 오류: {e}")

    def process_db_file_keep(self, file_path, keep_refid):
        """keep_refid가 아닌 모든 refid 데이터 삭제"""
        removed_count = 0
        new_lines = []
        
        with open(file_path, 'r', encoding='utf-8') as f:
            for line in f:
                try:
                    data = json.loads(line)
                    refid = data.get('__refid', '').strip()
                    
                    if refid and refid != keep_refid:
                        removed_count += 1
                    else:
                        new_lines.append(line)
                except:
                    new_lines.append(line)
        
        with open(file_path, 'w', encoding='utf-8') as f:
            for l in new_lines: f.write(l)
            
        return removed_count

    def run_keep_main(self):
        keep_id = self.selected_refid.get()
        if not keep_id:
            messagebox.showwarning("선택 안함", "살려둘 메인 계정을 선택해주세요.")
            return
            
        keep_name = self.user_map.get(keep_id, "Unknown")
        
        if not self.check_file_lock(self.sdvx_path) or not self.check_file_lock(self.core_path):
            messagebox.showerror("서버 실행 중!", "파일이 사용 중입니다!\n서버를 끄고 다시 눌러주세요.")
            return

        if not messagebox.askyesno("최종 확인", f"계정: [{keep_name}]\n\n이 계정만 남기고 나머지 모든 데이터를 삭제하시겠습니까?"):
            return

        try:
            shutil.copy(self.core_path, self.core_path + ".bak_before_delete")
            shutil.copy(self.sdvx_path, self.sdvx_path + ".bak_before_delete")
        except: pass

        try:
            sdvx_del = self.process_db_file_keep(self.sdvx_path, keep_id)
            core_del = self.process_db_file_keep(self.core_path, keep_id)

            msg = (
                f"=== 정리 완료 ===\n\n"
                f"[{keep_name}] 계정 외의 데이터:\n"
                f"- SDVX DB: {sdvx_del}줄 삭제\n"
                f"- Core DB: {core_del}줄 삭제\n\n"
                f"이제 서버를 켜서 확인해보세요."
            )
            messagebox.showinfo("성공", msg)
            self.refresh_user_list()
            
        except Exception as e:
            messagebox.showerror("오류", f"작업 실패: {e}")

    def run(self):
        self.root.mainloop()

if __name__ == "__main__":
    app = RollbackApp()
    app.run()