# chambai.py

Trình chấm bài tự động, có thể dùng thay thế cho Themis để chấm bài thi chọn học sinh giỏi Tin học. 

## Cài đặt
A. Bạn phải cài đặt các trình biên dịch / thông dịch:
1. `mingw` để biên dịch mã nguồn c++
  + winlibs.com / UCRT runtime
2. `python` hoặc `pypy` để chạy code python
  + python.org
  + pypy.org
3. `freepascal` để biên dịch mã nguồn pascal
  + frepascal.org

B. Thêm đường dẫn đến các trình biên dịch để có thể gọi các lệnh sau:
+ `g++`
+ `fpc`
+ `python` hoặc `pypy`

## Chuẩn bị để chấm nhanh
Bạn tạo một thư mục làm việc chứa 2 thư mục con `Tasks`, `Bailam` và tệp `chambai.py`:
+ Thư mục `Tasks` chưa các bộ test các bài tập;
+ Thư mục `Bailam` chứa bài làm của các học sinh;
+ Nháy kép file `chambai.py` để chấm bài
  Kết quả chấm sẽ được ghi vào tệp `ketqua.csv` và `chitiet.log`
  
## Sử dụng chambai.py nâng cao
Các tham số:

 -s nguồn (bài làm của học sinh hoặc thư mục chứa bài làm)

 -t bộ test (có thể là 1 test cụ thể)

 Ví dụ sử dụng:

 A. Chấm 1 bài làm:

+ Chấm 1 bài với cả bộ test: `python chambai.py -s abc.cpp -t bo_test_goc/abc/`

+ Chỉ chấm với 1 test cụ thể (để debug): `python chambai.py -s abc.cpp -t bo_test_goc/abc/test2.inp`

+ Chấm và ghi log tất cả test sai: `python chambai.py -s abc.cpp -t bo_test_goc/abc/ --log-all`

B. Chấm 1 học sinh (có nhiều bài trong 1 thư mục):
Giả sử thư mục `NguyenVanA` chứa `bai1.cpp` và `bai2.cpp`. Trình chấm sẽ tự động tìm thư mục test tên `bai1` và `bai2` bên trong `bo_test_goc` để chấm tương ứng.

+ Lệnh: `python chambai.py -s NguyenVanA/ -t bo_test_goc/`

C. Chấm toàn bộ lớp nhiều học sinh (mỗi HS 1 thư mục):
Giả sử bạn gom bài vào thư mục `Lop10Tin`, bên trong có các thư mục con `HS01`, `HS02`,...
Lệnh: `python chambai.py -s Lop10Tin/ -t bo_test_goc/`

Written by `Tran Huu Nam` - huunam0@gmail.com - 2026
