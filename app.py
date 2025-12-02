from flask import Flask, render_template, request, jsonify
import random
import json
import os  # Thư viện để kiểm tra file

# Tên file lưu trữ dữ liệu
DATA_FILE = 'books_data.json'


# --- 1. CẤU TRÚC DỮ LIỆU ---

class Book:
    """Cấu trúc dữ liệu cho một cuốn sách"""

    def __init__(self, isbn, title, author, category, year):
        self.isbn = str(isbn)
        self.title = title
        self.author = author
        self.category = category
        self.year = year

    def to_dict(self):
        """Chuyển đổi đối tượng Book thành dict để lưu vào JSON/gửi qua JSON"""
        return {
            "isbn": self.isbn,
            "title": self.title,
            "author": self.author,
            "category": self.category,
            "year": self.year
        }


class HashTableChaining:
    """Bảng băm sử dụng phương pháp Separate Chaining"""

    def __init__(self, size=50):
        self.size = size
        self.table = [[] for _ in range(self.size)]

    def _hash_function(self, key):
        """Hàm Băm: Chuyển đổi ISBN (chuỗi) thành chỉ mục"""
        hash_value = sum(ord(char) for char in key)
        return hash_value % self.size

    # --- THAO TÁC CƠ BẢN ---

    def insert(self, book):
        """Thêm mới sách vào bảng băm (hoặc cập nhật nếu trùng ISBN)"""
        index = self._hash_function(book.isbn)
        bucket = self.table[index]

        for i, existing_book in enumerate(bucket):
            if existing_book.isbn == book.isbn:
                # ISBN đã tồn tại -> Cập nhật
                bucket[i] = book
                return True, f"Sách ISBN {book.isbn} đã tồn tại, dữ liệu được cập nhật tại index {index}."

        # Chèn sách mới (xử lý va chạm bằng cách thêm vào cuối danh sách)
        bucket.append(book)
        return True, f"Thêm sách '{book.title}' thành công tại index {index}."

    def search(self, isbn):
        """Tìm kiếm sách theo Key (ISBN)"""
        index = self._hash_function(isbn)
        bucket = self.table[index]

        for book in bucket:
            if book.isbn == isbn:
                return book

        return None

    def delete(self, isbn):
        """Xóa sách theo Key (ISBN)"""
        index = self._hash_function(isbn)
        bucket = self.table[index]

        for i, book in enumerate(bucket):
            if book.isbn == isbn:
                del bucket[i]
                return True, f"Xóa sách ISBN {isbn} thành công tại index {index}."

        return False, f"Không tìm thấy sách với ISBN {isbn} để xóa."

    def get_all_data(self):
        """Lấy tất cả sách và thông tin bucket cho giao diện web"""
        all_books = []
        bucket_info = {}
        book_count = 0
        for index, bucket in enumerate(self.table):
            if bucket:
                bucket_info[index] = [book.to_dict() for book in bucket]
                all_books.extend([book.to_dict() for book in bucket])
                book_count += len(bucket)
        return all_books, bucket_info, book_count


# --- 2. HÀM TẠO DỮ LIỆU GIẢ ĐỊNH & LƯU/NẠP (Persistence) ---

def generate_random_books(num_books):
    """Tạo ngẫu nhiên một danh sách các đối tượng Book."""
    titles = ["Toán Học Cao Cấp", "Vật Lý Đại Cương", "Lập Trình Python", "Cấu Trúc Dữ Liệu", "Trí Tuệ Nhân Tạo",
              "Sử Việt", "Địa Lý", "Hóa Học", "Sinh Học"]
    authors = ["Nguyễn Văn A", "Trần Thị B", "Lê Văn C", "Phạm Thị D"]
    categories = ["Khoa Học", "Kỹ Thuật", "Văn Học", "Lịch Sử", "Giáo Trình"]

    books = []
    isbn_set = set()

    while len(books) < num_books:
        new_isbn = str(random.randint(1000000000000, 9999999999999))
        if new_isbn in isbn_set:
            continue

        isbn_set.add(new_isbn)

        book = Book(
            isbn=new_isbn,
            title=random.choice(titles) + " Tập " + str(random.randint(1, 3)),
            author=random.choice(authors),
            category=random.choice(categories),
            year=random.randint(2000, 2024)
        )
        books.append(book)
    return books


def save_data_to_json(ht):
    """Lưu trữ toàn bộ cấu trúc Hash Table vào file JSON."""
    try:
        # Chuẩn bị dữ liệu để lưu: list[bucket_index] -> list[book_dict]
        json_data = {
            "size": ht.size,
            "table_data": [
                [book.to_dict() for book in bucket]
                for bucket in ht.table
            ]
        }
        with open(DATA_FILE, 'w', encoding='utf-8') as f:
            # indent=4 giúp file JSON dễ đọc hơn
            json.dump(json_data, f, ensure_ascii=False, indent=4)
        return True
    except Exception as e:
        print(f"LỖI LƯU DỮ LIỆU: {e}")
        return False


def load_data_from_json(ht):
    """Nạp dữ liệu từ file JSON vào cấu trúc Hash Table hiện tại."""
    try:
        with open(DATA_FILE, 'r', encoding='utf-8') as f:
            json_data = json.load(f)

        # Nạp dữ liệu vào bảng băm (table)
        for index, bucket_data in enumerate(json_data['table_data']):
            for book_dict in bucket_data:
                # Tái tạo đối tượng Book từ dict
                book = Book(**book_dict)
                # Chèn vào bucket tương ứng
                ht.table[index].append(book)
        return True
    except FileNotFoundError:
        # Nếu file chưa tồn tại
        return False
    except Exception as e:
        print(f"LỖI NẠP DỮ LIỆU: {e}")
        return False


def initialize_data(ht, num_books=100):
    """Kiểm tra file JSON. Nếu có thì Nạp, nếu không thì Sinh mới và Lưu."""

    # 1. Kiểm tra và Nạp dữ liệu
    if os.path.exists(DATA_FILE):
        if load_data_from_json(ht):
            # Lấy số lượng sách đã nạp
            _, _, book_count = ht.get_all_data()
            print(f"\n---> Nạp thành công {book_count} sách từ file {DATA_FILE}. Dữ liệu bền vững đã kích hoạt. <---")
            return
        else:
            print("\n---> Lỗi nạp dữ liệu từ file JSON, sẽ tạo dữ liệu mới. <---")

    # 2. Sinh mới và Lưu dữ liệu (chỉ chạy khi chưa có file hoặc lỗi nạp)
    print("\n---> File JSON không tồn tại hoặc lỗi. Bắt đầu sinh 100 sách ngẫu nhiên và lưu vào file... <---")
    random_books = generate_random_books(num_books)
    for book in random_books:
        ht.insert(book)

    save_data_to_json(ht)
    print(f"\n---> Sinh và Lưu thành công {num_books} sách vào file {DATA_FILE}. <---")


# --- 3. THIẾT LẬP FLASK VÀ ENDPOINT API ---

app = Flask(__name__)
HT = HashTableChaining(size=50)

# Gọi hàm khởi tạo dữ liệu ngay khi ứng dụng khởi động
initialize_data(HT, 100)


@app.route('/')
def index():
    return render_template('index.html')


@app.route('/api/insert', methods=['POST'])
def api_insert():
    data = request.json
    try:
        new_book = Book(
            data['isbn'], data['title'], data['author'],
            data['category'], int(data['year'])
        )
        success, message = HT.insert(new_book)
        # BƯỚC QUAN TRỌNG: Lưu dữ liệu sau khi thêm/cập nhật
        if success:
            save_data_to_json(HT)
        return jsonify({"success": success, "message": message})
    except Exception as e:
        return jsonify({"success": False, "message": f"Lỗi chèn dữ liệu: {e}"})


@app.route('/api/search/<isbn>', methods=['GET'])
def api_search(isbn):
    book = HT.search(isbn)
    if book:
        return jsonify({"success": True, "book": book.to_dict()})
    return jsonify({"success": False, "message": f"Không tìm thấy sách với ISBN {isbn}"})


@app.route('/api/delete/<isbn>', methods=['DELETE'])
def api_delete(isbn):
    success, message = HT.delete(isbn)
    # BƯỚC QUAN TRỌNG: Lưu dữ liệu sau khi xóa
    if success:
        save_data_to_json(HT)
    return jsonify({"success": success, "message": message})


@app.route('/api/data', methods=['GET'])
def api_get_data():
    all_books, bucket_info, book_count = HT.get_all_data()
    return jsonify({
        "books": all_books,
        "bucket_info": bucket_info,
        "hash_table_size": HT.size,
        "book_count": book_count
    })


if __name__ == '__main__':
    app.run(debug=True)