# chambai.py
# Trình chấm bài tự động - 2026
import os
import subprocess
import time
import argparse
import json
import shutil
import csv
from datetime import datetime
import sys

# Kích hoạt chế độ hiển thị màu ANSI trên Windows 10/11
os.system('')

# --- CÁC MÃ MÀU ANSI ---
C_RESET = "\033[0m"
C_AC    = "\033[92m" # Xanh lá
C_WA    = "\033[91m" # Đỏ
C_TLE   = "\033[93m" # Vàng
C_RTE   = "\033[95m" # Tím
C_ERR   = "\033[91m" # Đỏ

def get_color(status):
    """Hàm tô màu cho trạng thái tương ứng"""
    s = status.strip()
    if s == "AC": return f"{C_AC}{status}{C_RESET}"
    if s == "WA": return f"{C_WA}{status}{C_RESET}"
    if s == "TLE": return f"{C_TLE}{status}{C_RESET}"
    if s == "RTE": return f"{C_RTE}{status}{C_RESET}"
    if "CE" in s or "ERR" in s: return f"{C_ERR}{status}{C_RESET}"
    return status

# --- CÁC HÀM TIỆN ÍCH ---

def load_config(test_dir):
    config_path = os.path.join(test_dir, 'config.json')
    default_config = {
        "io_mode": "std", 
        "time_limit": 1.0,
        "default_score": 1.0,
        "custom_scores": {},
        "test_format": "themis" 
    }
    if os.path.isfile(config_path):
        try:
            with open(config_path, 'r', encoding='utf-8') as f:
                config = json.load(f)
                default_config.update(config)
        except Exception as e:
            pass 
    return default_config

def compile_source(source_file):
    file_name, ext = os.path.splitext(source_file)
    ext = ext.lower() 
    
    if ext == '.cpp':
        exe_file = file_name + (".exe" if os.name == 'nt' else "")
        compile_cmd = ['g++', '-std=c++17', '-O2', source_file, '-o', exe_file]
        compile_process = subprocess.run(compile_cmd, capture_output=True, text=True)
        if compile_process.returncode != 0:
            return None, compile_process.stderr
        return exe_file, None
        
    elif ext == '.pas':
        exe_file = file_name + (".exe" if os.name == 'nt' else "")
        compile_process = subprocess.run(['fpc', source_file], capture_output=True, text=True)
        if compile_process.returncode != 0:
            return None, compile_process.stdout
        obj_file = file_name + (".o" if os.name != 'nt' else ".obj")
        if os.path.isfile(obj_file): 
            try: os.remove(obj_file)
            except: pass
        return exe_file, None
        
    elif ext == '.py':
        return source_file, None
        
    return None, f"Không hỗ trợ ngôn ngữ có đuôi '{ext}'"

def log_failure(log_file_path, test_name, expected, actual):
    with open(log_file_path, 'a', encoding='utf-8') as f:
        f.write(f"\n[{test_name}] THẤT BẠI\n")
        f.write(f"--- Output Mẫu (Expected) ---\n{expected}\n")
        f.write(f"--- Output Bài Làm (Actual) ---\n{actual}\n")
        f.write("-" * 40 + "\n")

# --- HÀM CHẤM CỐT LÕI ---

def grade_single_test(run_cmd, inp_path, out_path, config, work_dir):
    time_limit = config.get('time_limit', 1.0)
    io_mode = config.get('io_mode', 'std')
    
    with open(out_path, 'r', encoding='utf-8') as f:
        expected_output = f.read().strip()

    actual_output = ""
    start_time = time.time()
    
    try:
        if io_mode == 'file':
            req_inp = os.path.join(work_dir, config['inp_file'])
            req_out = os.path.join(work_dir, config['out_file'])
            
            shutil.copy(inp_path, req_inp)
            if os.path.isfile(req_out): 
                try: os.remove(req_out)
                except: pass
            
            process = subprocess.run(run_cmd, cwd=work_dir, capture_output=True, text=True, timeout=time_limit)
            
            if process.returncode == 0:
                if os.path.isfile(req_out):
                    with open(req_out, 'r', encoding='utf-8') as f:
                        actual_output = f.read().strip()
                else:
                    return "RTE", "Không sinh ra file output", expected_output, ""
        else:
            with open(inp_path, 'r', encoding='utf-8') as fin:
                process = subprocess.run(run_cmd, stdin=fin, cwd=work_dir, capture_output=True, text=True, timeout=time_limit)
            actual_output = process.stdout.strip()
            
        elapsed = time.time() - start_time
        
        if process.returncode != 0:
            return "RTE", f"Lỗi thực thi ({elapsed:.2f}s)", expected_output, process.stderr
            
        actual_lines = [line.rstrip() for line in actual_output.splitlines()]
        expected_lines = [line.rstrip() for line in expected_output.splitlines()]
        
        if actual_lines == expected_lines:
            return "AC ", f"Chính xác ({elapsed:.2f}s)", expected_output, actual_output
        else:
            return "WA ", f"Sai kết quả ({elapsed:.2f}s)", expected_output, actual_output
            
    except subprocess.TimeoutExpired:
        return "TLE", f"Quá thời gian (> {time_limit}s)", expected_output, "Timeout"
    except FileNotFoundError:
        return "ERR", "Lỗi: Không tìm thấy trình biên dịch.", expected_output, ""

def grade_problem(source_file, test_target, student_name, detail_log_path, log_all=False, compact=True):
    problem_base_name = os.path.splitext(os.path.basename(source_file))[0].upper()
    detail_lines = [f"\n[{student_name}] - BÀI: {problem_base_name}"]
    
    if compact:
        print(f" {problem_base_name:12} | ", end="", flush=True)
    else:
        print(f"\n{'='*65}\nĐANG CHẤM: {os.path.basename(source_file)} (HS: {student_name})\n{'='*65}")
    
    work_dir = os.path.dirname(source_file) or '.'
    exe_file, err = compile_source(source_file)
    
    if not exe_file:
        detail_lines.append("  => [CE] LỖI BIÊN DỊCH")
        with open(detail_log_path, 'a', encoding='utf-8') as f: f.write("\n".join(detail_lines) + "\n")
        
        if compact: print(f"{get_color('[CE]')} LỖI BIÊN DỊCH | 0.0 đ")
        else: print(f"{get_color('[CE] Lỗi biên dịch:')}\n{err}")
        return problem_base_name, 0.0

    ext = os.path.splitext(source_file)[1].lower()
    run_cmd = [f"{exe_file}" if os.name == 'nt' else f"./{os.path.basename(exe_file)}"] if ext in ['.cpp', '.pas'] else ['pypy', os.path.basename(source_file)]
    
    test_dir = test_target if os.path.isdir(test_target) else os.path.dirname(test_target)
    config = load_config(test_dir)
    test_format = config.get('test_format', 'flat')
    
    test_cases = []

    if os.path.isfile(test_target):
        test_name = os.path.splitext(os.path.basename(test_target))[0]
        out_path = os.path.splitext(test_target)[0] + '.out'
        if not os.path.isfile(out_path): out_path = os.path.splitext(test_target)[0] + '.ans'
        if os.path.isfile(out_path): test_cases.append((test_name, test_target, out_path))
    else:
        if test_format == 'flat':
            test_files = [f for f in os.listdir(test_dir) if f.lower().endswith('.inp')]
            test_files.sort(key=lambda f: int(''.join(filter(str.isdigit, f)) or 0))
            for inp_file in test_files:
                test_name = os.path.splitext(inp_file)[0]
                inp_path = os.path.join(test_dir, inp_file)
                out_path = os.path.join(test_dir, test_name + '.out')
                if not os.path.isfile(out_path): out_path = os.path.join(test_dir, test_name + '.ans')
                if os.path.isfile(out_path): test_cases.append((test_name, inp_path, out_path))
                    
        elif test_format == 'themis':
            subdirs = [d for d in os.listdir(test_dir) if os.path.isdir(os.path.join(test_dir, d))]
            subdirs.sort(key=lambda d: int(''.join(filter(str.isdigit, d)) or 0))
            for d in subdirs:
                d_path = os.path.join(test_dir, d)
                inp_path, out_path = None, None
                for f in os.listdir(d_path):
                    if f.lower().endswith('.inp'): inp_path = os.path.join(d_path, f)
                    elif f.lower().endswith(('.out', '.ans')): out_path = os.path.join(d_path, f)
                if inp_path and out_path: test_cases.append((d, inp_path, out_path))

    if not test_cases:
        if compact: print(f"{get_color('[ERR]')} KHÔNG CÓ TEST | 0.0 đ")
        else: print(f"{get_color('[ERR]')} Không tìm thấy bộ test hợp lệ tại {test_target} (Format: {test_format})")
        return problem_base_name, 0.0

    default_score = config.get('default_score', 1.0)
    custom_scores = config.get('custom_scores', {})

    log_file_path = os.path.join(work_dir, f"{os.path.basename(source_file)}_error.log")
    if os.path.isfile(log_file_path): 
        try: os.remove(log_file_path)
        except: pass
    
    correct_cnt, total_cnt = 0, len(test_cases)
    earned_score, total_score = 0.0, 0.0
    has_logged = False
    
    for test_name, inp_path, out_path in test_cases:
        test_max_score = custom_scores.get(test_name, default_score)
        total_score += test_max_score

        status, msg, expected, actual = grade_single_test(run_cmd, inp_path, out_path, config, work_dir)
        
        if status == "AC ":
            correct_cnt += 1
            earned_score += test_max_score
            score_str = f"[{test_max_score:g}/{test_max_score:g} đ]"
        else:
            score_str = f"[0/{test_max_score:g} đ]"
            if log_all or not has_logged:
                log_failure(log_file_path, test_name, expected, actual)
                has_logged = True

        log_msg_file = f"{test_name:10} | {status} | {score_str:12} | {msg}"
        detail_lines.append("  + " + log_msg_file)

        colored_status = get_color(status)
        if compact:
            print(colored_status.strip(), end=" ", flush=True) 
        else:
            print(f"{test_name:10} | {colored_status} | {score_str:12} | {msg}")

    detail_lines.append(f"  => ĐIỂM BÀI NÀY: {earned_score:g} / {total_score:g} đ")
    with open(detail_log_path, 'a', encoding='utf-8') as f:
        f.write("\n".join(detail_lines) + "\n")

    if compact:
        print(f"| {earned_score:g}/{total_score:g} đ")
    else:
        print(f"\n---> TỔNG KẾT {os.path.basename(source_file)}: {correct_cnt}/{total_cnt} test đúng.")
        print(f"---> ĐIỂM SỐ: {earned_score:g} / {total_score:g} điểm.")

    if ext in ['.cpp', '.pas'] and os.path.isfile(exe_file):
        try: os.remove(exe_file)
        except Exception: pass 
            
    if config.get('io_mode') == 'file':
        req_inp, req_out = os.path.join(work_dir, config['inp_file']), os.path.join(work_dir, config['out_file'])
        try:
            if os.path.isfile(req_inp): os.remove(req_inp)
            if os.path.isfile(req_out): os.remove(req_out)
        except: pass

    return problem_base_name, earned_score

# --- ĐIỀU HƯỚNG VÀ XUẤT CSV ---

def main():
    parser = argparse.ArgumentParser(description="Trình chấm bài tự động - Trần Hữu Nam hsgtin.vn")
    parser.add_argument("-s", "--source", required=False, help="Đường dẫn: 1 file / Thư mục 1 HS / Thư mục nhiều HS")
    parser.add_argument("-t", "--test", required=False, help="Đường dẫn: 1 file (.inp) / Thư mục test")
    parser.add_argument("-p", "--problem", required=False, help="Tên bài muốn chấm lại (Ví dụ: BAI4)")
    parser.add_argument("--log-all", action="store_true", help="Ghi log tất cả test sai")
    # Đã đổi cờ -c thành -v (verbose) để bật chế độ chi tiết
    parser.add_argument("-v", "--verbose", action="store_true", help="Trình bày kết quả chi tiết theo từng dòng (mặc định là hiển thị rút gọn ngang)")
    
    args = parser.parse_args()
    source = args.source
    test = args.test
    target_problem = args.problem.upper() if args.problem else None
    
    # Mặc định is_compact sẽ là True, chỉ False khi có cờ -v
    is_compact = not args.verbose

    if not source and not test:
        if os.path.isdir("BaiLam") and os.path.isdir("Tasks"):
            if not is_compact: print("\n[HỆ THỐNG] Tự động nhận diện thư mục 'BaiLam' và 'Tasks'")
            source = "BaiLam"
            test = "Tasks"
        else:
            print("Lỗi: Không tìm thấy tham số -s, -t và cũng không có sẵn thư mục 'BaiLam', 'Tasks'.")
            return
    elif not source or not test:
        print("Lỗi: Bạn phải truyền đủ cả 2 tham số -s và -t.")
        return

    valid_exts = ('.cpp', '.py', '.pas')
    scoreboard = {} 
    all_problems = set()
    
    detail_log_path = 'chitiet.log'
    mode = 'a' if target_problem else 'w'
    with open(detail_log_path, mode, encoding='utf-8') as f:
        msg = f"--- LOG CHẤM LẠI BÀI '{target_problem}' LÚC {datetime.now().strftime('%Y-%m-%d %H:%M:%S')} ---\n" if target_problem else f"--- LOG CHẤM BÀI LÚC {datetime.now().strftime('%Y-%m-%d %H:%M:%S')} ---\n"
        f.write(msg)

    if os.path.isfile(source):
        student_name = os.path.basename(os.path.dirname(os.path.abspath(source))) or "Khach"
        scoreboard[student_name] = {}
        prob_name, score = grade_problem(source, test, student_name, detail_log_path, args.log_all, is_compact)
        scoreboard[student_name][prob_name] = score
        all_problems.add(prob_name)

    elif os.path.isdir(source):
        items = os.listdir(source)
        is_student_dir = any(f.lower().endswith(valid_exts) for f in items)
        
        if is_student_dir:
            student_name = os.path.basename(os.path.normpath(source))
            scoreboard[student_name] = {}
            if not is_compact: print(f"\n[PHÁT HIỆN THƯ MỤC 1 HỌC SINH] {source}")
            else: print(f"\n{'#'*60}\nHỌC SINH: {C_AC}{student_name}{C_RESET}\n{'#'*60}")
            
            for file_name in items:
                if file_name.lower().endswith(valid_exts):
                    base_name = os.path.splitext(file_name)[0]
                    if target_problem and base_name.upper() != target_problem: continue
                        
                    src_path = os.path.join(source, file_name)
                    test_target = os.path.join(test, base_name) if os.path.isdir(os.path.join(test, base_name)) else test
                    
                    prob_name, score = grade_problem(src_path, test_target, student_name, detail_log_path, args.log_all, is_compact)
                    scoreboard[student_name][prob_name] = score
                    all_problems.add(prob_name)
        else:
            student_dirs = [os.path.join(source, d) for d in items if os.path.isdir(os.path.join(source, d))]
            for s_dir in student_dirs:
                student_name = os.path.basename(s_dir)
                scoreboard[student_name] = {}
                if not is_compact: print(f"\n{'#'*60}\nHỌC SINH: {student_name}\n{'#'*60}")
                else: print(f"\n{'#'*60}\nHỌC SINH: {C_AC}{student_name}{C_RESET}\n{'#'*60}")
                
                for file_name in os.listdir(s_dir):
                    if file_name.lower().endswith(valid_exts):
                        base_name = os.path.splitext(file_name)[0]
                        if target_problem and base_name.upper() != target_problem: continue
                            
                        src_path = os.path.join(s_dir, file_name)
                        test_target = os.path.join(test, base_name) if os.path.isdir(os.path.join(test, base_name)) else test
                        
                        prob_name, score = grade_problem(src_path, test_target, student_name, detail_log_path, args.log_all, is_compact)
                        scoreboard[student_name][prob_name] = score
                        all_problems.add(prob_name)

    # --- TÍNH NĂNG GỘP (MERGE) VỚI KẾT QUẢ CŨ NẾU CÓ ---
    csv_path = 'ketqua.csv'
    old_data = {}
    
    if os.path.isfile(csv_path):
        try:
            with open(csv_path, 'r', encoding='utf-8-sig') as csvfile:
                reader = csv.DictReader(csvfile)
                for row in reader:
                    hs = row.get('Học sinh')
                    if hs:
                        old_data[hs] = {}
                        for k, v in row.items():
                            if k not in ['Học sinh', 'Tổng điểm']:
                                try: old_data[hs][k] = float(v)
                                except: old_data[hs][k] = 0.0
                                all_problems.add(k)
        except Exception: pass

    for student, scores in scoreboard.items():
        if student not in old_data: old_data[student] = {}
        for p, s in scores.items(): old_data[student][p] = s

    if old_data:
        sorted_problems = sorted(list(all_problems))
        fieldnames = ['Học sinh'] + sorted_problems + ['Tổng điểm']
        sorted_students = sorted(old_data.keys(), key=lambda hs: sum(old_data[hs].values()), reverse=True)
        
        with open(csv_path, 'w', encoding='utf-8-sig', newline='') as csvfile:
            writer = csv.DictWriter(csvfile, fieldnames=fieldnames)
            writer.writeheader()
            
            for student in sorted_students:
                row = {'Học sinh': student}
                total = 0.0
                for p in sorted_problems:
                    s = old_data[student].get(p, 0.0)
                    row[p] = s
                    total += s
                row['Tổng điểm'] = total
                writer.writerow(row)
                
        print(f"\n{C_AC}{'*'*50}{C_RESET}")
        if target_problem: print(f"{C_AC} Đã gộp điểm '{target_problem}' mới vào: {csv_path}{C_RESET}")
        else: print(f"{C_AC} HOÀN TẤT! Đã lưu bảng điểm vào: {csv_path}{C_RESET}")
        print(f"{C_AC}{'*'*50}{C_RESET}\n")

if __name__ == "__main__":
    main()
