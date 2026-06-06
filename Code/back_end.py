from flask import Flask, request, jsonify
from flask_cors import CORS
import pymysql
import jwt
from functools import wraps
from datetime import datetime, timezone, timedelta
from werkzeug.security import generate_password_hash, check_password_hash

app = Flask(__name__)
CORS(app)

SECRET_KEY = 'dormitory_management_secret_key'

def get_connection():
    return pymysql.connect(host='localhost', user='root', password='123456', database='dorm', cursorclass=pymysql.cursors.DictCursor)

def token_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        auth_header = request.headers.get('Authorization')
        if not auth_header or not auth_header.startswith('Bearer '):
            return jsonify({'message': '缺少认证Token'}), 401
        
        token = auth_header.split(" ")[1]
        try:
            data = jwt.decode(token, SECRET_KEY, algorithms=["HS256"])
            request.user = data
        except jwt.ExpiredSignatureError:
            return jsonify({'message': 'Token已过期'}), 401
        except jwt.InvalidTokenError:
            return jsonify({'message': '无效的Token'}), 401
            
        return f(*args, **kwargs)
    return decorated

# 管理员或学生登录
@app.route('/api/login', methods=['POST'])
def login():
    data = request.json
    role = data.get('role')
    username = data.get('username')
    password = data.get('password')

    conn = get_connection()
    user_id = None
    try:
        with conn.cursor() as cursor:
            if role == 'student':
                cursor.execute("SELECT Student_ID, Password FROM Student WHERE Username=%s", (username,))
                user = cursor.fetchone()
                
                if user and check_password_hash(user['Password'], password):
                    user_id = user['Student_ID']
                    
            elif role == 'admin':
                cursor.execute("SELECT Admin_ID, Password FROM Admin WHERE Username=%s", (username,))
                user = cursor.fetchone()
                if user and check_password_hash(user['Password'], password):
                    user_id = user['Admin_ID']
                    
        if user_id:
            token = jwt.encode({
                'role': role,
                'id': user_id,
                # 'exp': datetime.datetime.utcnow() + datetime.timedelta(hours=24)
                'exp': datetime.now(timezone.utc) + timedelta(hours=24)
            }, SECRET_KEY, algorithm="HS256")
            return jsonify({'token': token})
        else:
            return jsonify({'message': '账号或密码错误'}), 401
    finally:
        conn.close()

# 学生住宿信息、缴费情况和维修状态
@app.route('/api/student/dashboard', methods=['GET'])
@token_required
def student_dashboard():
    student_id = request.user['id']
    conn = get_connection()
    try:
        with conn.cursor() as cursor:
            cursor.execute("SELECT * FROM View_Student_Accommodation WHERE Student_ID=%s", (student_id,))
            info = cursor.fetchone() or {'Name': '未分配', 'Student_ID': student_id, 'Building_Name': '无', 'Room_Number': '无'}
            
            cursor.execute("SELECT Room_ID FROM Student WHERE Student_ID=%s", (student_id,))
            room_res = cursor.fetchone()
            room_id = room_res['Room_ID'] if room_res else None

            cursor.execute("SELECT Total_Debt FROM View_Student_Debt WHERE Student_ID=%s", (student_id,))
            debt_res = cursor.fetchone()
            acc_debt = debt_res['Total_Debt'] if debt_res else 0

            util_debt = 0
            if room_id:
                cursor.execute("SELECT SUM(Amount_Due) as util_debt FROM Utility_Bill WHERE Room_ID=%s AND State = '未支付'", (room_id,))
                util_debt = cursor.fetchone()['util_debt'] or 0
                
            warning_amount = float(acc_debt) + float(util_debt)

            latest_maintenance = None
            if room_id:
                cursor.execute("SELECT State FROM Maintenance_Record WHERE Room_ID=%s ORDER BY Record_ID DESC LIMIT 1", (room_id,))
                latest_maintenance = cursor.fetchone()

        return jsonify({
            'info': info,
            'warningAmount': warning_amount,
            'latestMaintenance': latest_maintenance
        })
    finally:
        conn.close()

@app.route('/api/student/roommates', methods=['GET'])
@token_required
def student_roommates():
    student_id = request.user['id']
    conn = get_connection()
    try:
        with conn.cursor() as cursor:
            cursor.execute("SELECT Room_ID FROM Student WHERE Student_ID=%s", (student_id,))
            room_res = cursor.fetchone()
            if not room_res or not room_res['Room_ID']:
                return jsonify([])
                
            cursor.execute("SELECT Name, Student_ID FROM Student WHERE Room_ID=%s AND Student_ID!=%s", (room_res['Room_ID'], student_id))
            roommates = cursor.fetchall()
        return jsonify(roommates)
    finally:
        conn.close()

# 住宿费和水电费明细
@app.route('/api/student/finances', methods=['GET'])
@token_required
def student_finances():
    student_id = request.user['id']
    conn = get_connection()
    try:
        with conn.cursor() as cursor:
            cursor.execute("SELECT Academic_Year, Semester, Amount_Due, Amount_Paid, State FROM Accommodation_Fee WHERE Student_ID=%s", (student_id,))
            acc_fees = cursor.fetchall()
            acc_total = sum([float(f['Amount_Due']) - float(f['Amount_Paid']) for f in acc_fees if f['State'] != '已缴清'])

            cursor.execute("SELECT Room_ID FROM Student WHERE Student_ID=%s", (student_id,))
            room_res = cursor.fetchone()
            util_fees = []
            util_total = 0
            if room_res and room_res['Room_ID']:
                cursor.execute("SELECT Bill_ID, Month, Amount_Due, State, Date_Paid FROM Utility_Bill WHERE Room_ID=%s", (room_res['Room_ID'],))
                util_fees = cursor.fetchall()
                util_total = sum([float(f['Amount_Due']) for f in util_fees if f['State'] == '未支付'])
                
        return jsonify({
            'accTotal': acc_total,
            'accFees': acc_fees,
            'utilTotal': util_total,
            'utilFees': util_fees
        })
    finally:
        conn.close()

# 报修
@app.route('/api/student/maintenance', methods=['GET', 'POST'])
@token_required
def student_maintenance():
    student_id = request.user['id']
    conn = get_connection()
    try:
        with conn.cursor() as cursor:
            cursor.execute("SELECT Room_ID FROM Student WHERE Student_ID=%s", (student_id,))
            room_res = cursor.fetchone()
            room_id = room_res['Room_ID'] if room_res else None

            if request.method == 'POST':
                if not room_id:
                    return jsonify({'message': '未分配房间，无法报修'}), 400
                data = request.json
                full_issue = f"[{data['type']}] {data['desc']}"
                cursor.execute("INSERT INTO Maintenance_Record (Room_ID, Issue_Type, State) VALUES (%s, %s, '待处理')", (room_id, full_issue))
                conn.commit()
                return jsonify({'message': '提交成功'})
            else:
                if not room_id:
                    return jsonify([])
                cursor.execute("SELECT Record_ID, Issue_Type, State FROM Maintenance_Record WHERE Room_ID=%s ORDER BY Record_ID DESC", (room_id,))
                return jsonify(cursor.fetchall())        
            
    except Exception as e:
        conn.rollback()
        return jsonify({'message': f'报修失败: {str(e)}'}), 500
    finally:
        conn.close()

# 支付费用
@app.route('/api/student/pay', methods=['POST'])
@token_required
def student_pay():
    student_id = request.user['id']
    pay_type = request.json.get('type')
    bill_id = request.json.get('billId')
    conn = get_connection()
    try:
        conn.begin()
        with conn.cursor() as cursor:
            if pay_type == 'accommodation':
                cursor.execute(
                    "UPDATE Accommodation_Fee SET Amount_Paid = Amount_Due, State = '已缴清', Date_Paid = CURDATE() "
                    "WHERE Student_ID = %s AND State != '已缴清'",
                    (student_id,)
                )
            elif pay_type == 'utility':
                if bill_id:
                    cursor.execute(
                        "UPDATE Utility_Bill SET State = '已支付', Date_Paid = CURDATE() "
                        "WHERE Bill_ID = %s AND State = '未支付'",
                        (bill_id,)
                    )
                else:
                    raise Exception("缺少账单ID(billId)参数")
            conn.commit()
        return jsonify({'message': '支付成功'})
    except Exception as e:
        conn.rollback()
        return jsonify({'message': f'支付失败: {str(e)}'}), 500
    finally:
        conn.close()

# 管理员主页，查看空床位、待处理维修、未缴费学生数目及住宿情况
@app.route('/api/admin/dashboard', methods=['GET'])
@token_required
def admin_dashboard():
    admin_id = request.user['id']
    conn = get_connection()
    try:
        with conn.cursor() as cursor:
            cursor.execute("SELECT SUM(Capacity - Current_Count) as emptyBeds FROM Room r JOIN Building b ON r.Building_ID=b.Building_ID WHERE b.Admin_ID=%s", (admin_id,))
            empty_beds = cursor.fetchone()['emptyBeds'] or 0
            
            cursor.execute("SELECT COUNT(*) as pendingMaint FROM View_Maintenance_Detail WHERE Admin_ID=%s AND State='待处理'", (admin_id,))
            pending_maint = cursor.fetchone()['pendingMaint'] or 0
            
            cursor.execute("SELECT COUNT(DISTINCT af.Student_ID) as unpaidCount FROM Accommodation_Fee af JOIN Student s ON af.Student_ID=s.Student_ID JOIN Room r ON s.Room_ID=r.Room_ID JOIN Building b ON r.Building_ID=b.Building_ID WHERE af.State != '已缴清' AND b.Admin_ID=%s", (admin_id,))
            unpaid_count = cursor.fetchone()['unpaidCount'] or 0
            
            cursor.execute("SELECT Building_Name, Room_Number, Current_Count, Capacity FROM View_Admin_Buidling WHERE Admin_ID=%s", (admin_id,))
            overview = cursor.fetchall()
            
        return jsonify({
            'kpi': {'emptyBeds': empty_beds, 'pendingMaint': pending_maint, 'unpaidCount': unpaid_count},
            'overview': overview
        })
    finally:
        conn.close()

# 住宿查询
@app.route('/api/admin/accommodation', methods=['GET'])
@token_required
def admin_accommodation_list():
    query = request.args.get('q', '')
    conn = get_connection()
    try:
        with conn.cursor() as cursor:
            sql = "SELECT * FROM View_Student_Accommodation"
            params = ()
            
            if query:
                sql += " WHERE Student_Name LIKE %s OR Student_ID LIKE %s OR Room_Number LIKE %s"
                like_val = f"%{query}%"
                params = (like_val, like_val, like_val)
                
            cursor.execute(sql, params)
            return jsonify(cursor.fetchall())
        
    finally:
        conn.close()

# 入住登记
@app.route('/api/admin/accommodation/checkin', methods=['POST'])
@token_required
def checkin():
    data = request.json
    student_id = data.get('studentId')
    room_id = data.get('roomId')

    conn = get_connection()
    try:
        conn.begin()
        with conn.cursor() as cursor:
            cursor.execute("SELECT Record_ID, Room_ID FROM Accommodation_Record WHERE Student_ID=%s AND State='在住'", (student_id,))
            existing = cursor.fetchone()
            if existing:
                raise Exception(f"该学生已在房间 {existing['Room_ID']} 入住，不能重复登记")

            cursor.execute("SELECT Capacity, Current_Count FROM Room WHERE Room_ID=%s FOR UPDATE", (room_id,))
            room = cursor.fetchone()

            if not room:
                raise Exception("房间不存在")

            cursor.execute(
                "INSERT INTO Accommodation_Record (Student_ID, Room_ID, Check_in_Date, State) VALUES (%s, %s, CURDATE(), '在住')",
                (student_id, room_id)
            )
        conn.commit()
        return jsonify({'message': '登记成功'})

    except Exception as e:
        conn.rollback()
        return jsonify({'message': f'登记失败: {str(e)}'}), 400
    finally:
        conn.close()

# 退宿登记
@app.route('/api/admin/accommodation/checkout', methods=['POST'])
@token_required
def checkout():
    student_id = request.json['studentId']
    conn = get_connection()
    try:
        conn.begin()
        with conn.cursor() as cursor:
            cursor.execute(
                "SELECT ar.Record_ID, ar.Room_ID FROM Accommodation_Record ar "
                "WHERE ar.Student_ID=%s AND ar.State='在住' FOR UPDATE",
                (student_id,)
            )
            rec = cursor.fetchone()
            if not rec:
                raise Exception("该学生当前没有在住记录或操作正在被处理")

            cursor.execute(
                "UPDATE Accommodation_Record SET Check_out_Date=CURDATE(), State='已退宿' "
                "WHERE Student_ID=%s AND State='在住'",
                (student_id,)
            )
        conn.commit()
        return jsonify({'message': '退宿成功'})
    except Exception as e:
        conn.rollback()
        return jsonify({'message': f'退宿失败: {str(e)}'}), 400
    finally:
        conn.close()

# 查询、指定住宿费
@app.route('/api/admin/fees', methods=['GET', 'PUT'])
@token_required
def admin_fees():
    conn = get_connection()
    try:
        with conn.cursor() as cursor:
            if request.method == 'GET':
                cursor.execute(
                    "SELECT af.Fee_ID, af.Student_ID, b.Building_ID, af.Academic_Year, "
                    "af.Amount_Due, af.Amount_Paid, af.State "
                    "FROM Accommodation_Fee af "
                    "LEFT JOIN Student s ON af.Student_ID = s.Student_ID "
                    "LEFT JOIN Room r ON s.Room_ID = r.Room_ID "
                    "LEFT JOIN Building b ON r.Building_ID = b.Building_ID"
                )
                return jsonify(cursor.fetchall())
            
            elif request.method == 'PUT':
                data = request.json
                if not data:
                    return jsonify({'message': '缺少请求数据'}), 400
                
                fee_id = data.get('feeId')
                amount_due = data.get('amountDue')
                amount_paid = data.get('amountPaid')
                
                cursor.execute(
                    "UPDATE Accommodation_Fee SET Amount_Due=%s, Amount_Paid=%s WHERE Fee_ID=%s", 
                    (amount_due, amount_paid, fee_id)
                )
                conn.commit()
                return jsonify({'message': '费用更新成功'})
            
    except Exception as e:
        conn.rollback()
        return jsonify({'message': f'费用操作失败: {str(e)}'}), 500        
    finally:
        conn.close()

# 批量导入住宿费
@app.route('/api/admin/fees/import', methods=['POST'])
@token_required
def admin_fees_import():
    data = request.json
    academic_year = data.get('year')
    semester = data.get('semester')
    amount = data.get('amount')

    if not all([academic_year, semester, amount]):
        return jsonify({'message': '缺少必要参数'}), 400

    conn = get_connection()
    try:
        with conn.cursor() as cursor:
            cursor.execute("SELECT Student_ID FROM Student WHERE Room_ID IS NOT NULL")
            students = cursor.fetchall()
            
            for s in students:
                cursor.execute(
                    "INSERT INTO Accommodation_Fee (Student_ID, Academic_Year, Semester, Amount_Due) VALUES (%s, %s, %s, %s)", 
                    (s['Student_ID'], academic_year, semester, float(amount))
                )
            conn.commit()
        return jsonify({'message': '导入成功'})
    except Exception as e:
        conn.rollback()
        return jsonify({'message': f'导入失败: {str(e)}'}), 500
    finally:
        conn.close()

# 批量调价
@app.route('/api/admin/fees/adjust', methods=['POST'])
@token_required
def adjust_fees():
    data = request.json
    building_id = data.get('buildingId')
    rate = data.get('rate')
    academic_year = data.get('academicYear')

    if not all([building_id, rate is not None, academic_year]):
        return jsonify({'message': '缺少必要参数(buildingId, rate, academicYear)'}), 400

    academic_year = academic_year.split('-')[0]

    conn = get_connection()
    try:
        with conn.cursor() as cursor:
            cursor.execute("CALL sp_Adjust_Fee(%s, %s, %s)",
                           (building_id, float(rate), academic_year))
            conn.commit()
        return jsonify({'message': '批量调价成功'})
    except pymysql.MySQLError as e:
        conn.rollback()
        error_msg = e.args[1] if len(e.args) > 1 else str(e)
        return jsonify({'message': f'调价失败: {error_msg}'}), 400
    finally:
        conn.close()

# 水电费录入
@app.route('/api/admin/utility/import', methods=['POST'])
@token_required
def admin_utility_import():
    data = request.json
    room_id = data.get('roomId')
    month = data.get('month') # 当月1号
    amount = data.get('amount')

    if not all([room_id, month, amount]):
        return jsonify({'message': '缺少必要参数(roomId, month, amount)'}), 400

    conn = get_connection()
    try:
        with conn.cursor() as cursor:
            cursor.execute("SELECT Room_ID FROM Room WHERE Room_ID=%s", (room_id,))
            if not cursor.fetchone():
                return jsonify({'message': '房间不存在'}), 404

            cursor.execute(
                "INSERT INTO Utility_Bill (Room_ID, Month, Amount_Due, State) VALUES (%s, %s, %s, '未支付')",
                (room_id, month, float(amount))
            )
            conn.commit()
        return jsonify({'message': '水电费录入成功'})
    except Exception as e:
        conn.rollback()
        return jsonify({'message': f'水电费录入失败: {str(e)}'}), 500
    finally:
        conn.close()

# 查看并修改维修记录
@app.route('/api/admin/maintenance', methods=['GET', 'PUT'])
@token_required
def admin_maintenance():
    conn = get_connection()
    try:
        with conn.cursor() as cursor:
            if request.method == 'GET':
                cursor.execute("SELECT Record_ID, Building_Name, Room_Number, Issue_Type, State FROM View_Maintenance_Detail WHERE State != '已处理'")
                return jsonify(cursor.fetchall())
            elif request.method == 'PUT':
                data = request.json
                cursor.execute("UPDATE Maintenance_Record SET State=%s WHERE Record_ID=%s", (data['status'], data['recordId']))
                conn.commit()
                return jsonify({'message': '状态更新成功'})
    except Exception as e:
        conn.rollback()
        return jsonify({'message': f'查看维修失败: {str(e)}'}), 500
    finally:
        conn.close()

# 批量毕业归档
@app.route('/api/admin/archive/graduate', methods=['POST'])
@token_required
def archive_graduate():
    student_ids = request.json.get('studentIds', [])
    if not student_ids:
         return jsonify({'message': '未提供需要归档的学生名单'}), 400

    conn = get_connection()
    try:
        conn.begin()
        with conn.cursor() as cursor:
            format_strings = ','.join(['%s'] * len(student_ids))
            
            cursor.execute(
                f"SELECT Student_ID, Room_ID FROM Student WHERE Student_ID IN ({format_strings})",
                tuple(student_ids)
            )
            existing_students = cursor.fetchall()
            existing_ids = {row['Student_ID'] for row in existing_students}
            missing = [sid for sid in student_ids if sid not in existing_ids]
            if missing:
                raise Exception(f"以下学生不存在: {', '.join(map(str, missing))}")

            for student in existing_students:
                if student['Room_ID'] is not None:
                    cursor.execute("UPDATE Room SET Current_Count = Current_Count - 1 WHERE Room_ID = %s", (student['Room_ID'],))

            cursor.execute(
                f"INSERT INTO Student_Archive (Student_ID, Username, Name, Gender, Birth) "
                f"SELECT Student_ID, Username, Name, Gender, Birth FROM Student WHERE Student_ID IN ({format_strings})",
                tuple(student_ids)
            )
            cursor.execute(
                f"INSERT INTO Accommodation_Fee_Archive (Fee_ID, Student_ID, Academic_Year, Semester, Amount_Due, Amount_Paid, Date_Due, Date_Paid, State) "
                f"SELECT Fee_ID, Student_ID, Academic_Year, Semester, Amount_Due, Amount_Paid, Date_Due, Date_Paid, State FROM Accommodation_Fee WHERE Student_ID IN ({format_strings})",
                tuple(student_ids)
            )
            cursor.execute(
                f"INSERT INTO Accommodation_Record_Archive (Record_ID, Student_ID, Room_ID, Check_in_Date, Check_out_Date) "
                f"SELECT Record_ID, Student_ID, Room_ID, Check_in_Date, COALESCE(Check_out_Date, CURRENT_DATE()) FROM Accommodation_Record WHERE Student_ID IN ({format_strings})",
                tuple(student_ids)
            )

            cursor.execute(f"DELETE FROM Accommodation_Record WHERE Student_ID IN ({format_strings})", tuple(student_ids))
            cursor.execute(f"DELETE FROM Accommodation_Fee WHERE Student_ID IN ({format_strings})", tuple(student_ids))
            cursor.execute(f"DELETE FROM Student WHERE Student_ID IN ({format_strings})", tuple(student_ids))

            conn.commit()
        return jsonify({'message': f'成功归档 {len(student_ids)} 名学生'})
    except Exception as e:
        conn.rollback()
        return jsonify({'message': f'归档失败: {str(e)}'}), 500
    finally:
        conn.close()


# 单个学生归档
@app.route('/api/admin/archive/graduate/single', methods=['POST'])
@token_required
def archive_single():
    student_id = request.json.get('studentId')
    if not student_id:
        return jsonify({'message': '未提供学生ID'}), 400

    conn = get_connection()
    try:
        conn.begin()
        with conn.cursor() as cursor:
            cursor.execute("SELECT Room_ID FROM Student WHERE Student_ID=%s", (student_id,))
            student = cursor.fetchone()
            if not student:
                raise Exception(f"学生 {student_id} 不存在")
            
            room_id = student['Room_ID']

            cursor.execute("INSERT INTO Student_Archive (Student_ID, Username, Name, Gender, Birth) SELECT Student_ID, Username, Name, Gender, Birth FROM Student WHERE Student_ID=%s", (student_id,))
            cursor.execute("INSERT INTO Accommodation_Fee_Archive (Fee_ID, Student_ID, Academic_Year, Semester, Amount_Due, Amount_Paid, Date_Due, Date_Paid, State) " \
            "SELECT Fee_ID, Student_ID, Academic_Year, Semester, Amount_Due, Amount_Paid, Date_Due, Date_Paid, State FROM Accommodation_Fee WHERE Student_ID=%s", (student_id,))
            cursor.execute("INSERT INTO Accommodation_Record_Archive (Record_ID, Student_ID, Room_ID, Check_in_Date, Check_out_Date) SELECT Record_ID, Student_ID, Room_ID, Check_in_Date," \
            " COALESCE(Check_out_Date, CURRENT_DATE()) FROM Accommodation_Record WHERE Student_ID=%s", (student_id,))

            cursor.execute("DELETE FROM Accommodation_Record WHERE Student_ID=%s", (student_id,))
            cursor.execute("DELETE FROM Accommodation_Fee WHERE Student_ID=%s", (student_id,))
            cursor.execute("DELETE FROM Student WHERE Student_ID=%s", (student_id,))

            if room_id:
                cursor.execute("UPDATE Room SET Current_Count = Current_Count - 1 WHERE Room_ID = %s", (room_id,))

            conn.commit()
        return jsonify({'message': f'学生 {student_id} 归档成功'})
    except Exception as e:
        conn.rollback() 
        return jsonify({'message': f'归档失败: {str(e)}'}), 500
    finally:
        conn.close()

# 查询学生列表
@app.route('/api/admin/students', methods=['GET'])
@token_required
def admin_students():
    year = request.args.get('year', '')
    room_status = request.args.get('roomStatus', '')  # 'in'：在住； 'none'：未分配
    conn = get_connection()
    try:
        with conn.cursor() as cursor:
            sql = "SELECT Student_ID, Name, Gender, Room_ID FROM Student WHERE 1=1"
            params = []
            if year:
                sql += " AND Student_ID LIKE %s"
                params.append(f"{year}%")
            if room_status == 'in':
                sql += " AND Room_ID IS NOT NULL"
            elif room_status == 'none':
                sql += " AND Room_ID IS NULL"
            cursor.execute(sql, params)
            return jsonify(cursor.fetchall())
    finally:
        conn.close()

# 学生档案查找
@app.route('/api/admin/archive', methods=['GET'])
@token_required
def query_archive():
    arc_type = request.args.get('type')
    student_id = request.args.get('id')
    conn = get_connection()
    try:
        with conn.cursor() as cursor:
            if arc_type == 'student':
                sql = "SELECT Student_ID, Name, Gender, Archive_Date, Reason FROM Student_Archive"
                params = ()
                if student_id:
                    sql += f" WHERE Student_ID LIKE %s"
                    like_val = f"%{student_id}%"
                    params = (like_val,)
                cursor.execute(sql, params)
            else:
                sql = "SELECT Fee_ID, Student_ID, Academic_Year, Amount_Due, State FROM Accommodation_Fee_Archive"
                params = ()
                if student_id:
                    sql += f" WHERE Student_ID LIKE %s"
                    like_val = f"%{student_id}%"
                    params = (like_val,)
                cursor.execute(sql, params)
            return jsonify(cursor.fetchall())
    finally:
        conn.close()

# 换宿舍
@app.route('/api/admin/accommodation/swap', methods=['POST'])
@token_required
def swap_room():
    data = request.json
    student_id = data.get('studentId')
    new_room_id = data.get('newRoomId')
    conn = get_connection()
    try:
        with conn.cursor() as cursor:
            cursor.execute("CALL sp_Swap_Room(%s, %s)", (student_id, new_room_id))
            conn.commit()
        return jsonify({'message': '宿舍调换成功'})
    except pymysql.MySQLError as e:
        conn.rollback()
        error_msg = e.args[1] if len(e.args) > 1 else str(e)
        return jsonify({'message': f'调换失败: {error_msg}'}), 400
    finally:
        conn.close()

# 添加学生账号
@app.route('/api/admin/student', methods=['POST'])
@token_required
def add_student():
    data = request.json
    student_id = data['studentId']
    username = data['username']
    raw_password = data['password']
    
    hashed_password = generate_password_hash(raw_password)

    conn = get_connection()
    try:
        with conn.cursor() as cursor:
            cursor.execute(
                "INSERT INTO Student (Student_ID, Username, Password, Name) VALUES (%s, %s, %s, %s)", 
                (student_id, username, hashed_password, data['name'])
            )
            conn.commit()
        return jsonify({'message': '学生添加成功'})
    except Exception as e:
        conn.rollback()
        return jsonify({'message': f'学生添加失败: {str(e)}'}), 500
    finally:
        conn.close()

# 修改密码
@app.route('/api/student/password', methods=['PUT'])
@token_required
def change_password():
    user_data = request.user
    role = user_data['role']
    user_id = user_data['id']
    old_raw_password = request.json.get('oldPassword')
    new_raw_password = request.json.get('newPassword')

    table = 'Student' if role == 'student' else 'Admin'
    id_col = 'Student_ID' if role == 'student' else 'Admin_ID'

    conn = get_connection()
    try:
        with conn.cursor() as cursor:
            cursor.execute(f"SELECT Password FROM {table} WHERE {id_col}=%s", (user_id,))
            user = cursor.fetchone()

            if not user or not check_password_hash(user['Password'], old_raw_password):
                return jsonify({'message': '旧密码不正确'}), 403

            new_hashed_password = generate_password_hash(new_raw_password)
            cursor.execute(
                f"UPDATE {table} SET Password = %s WHERE {id_col} = %s",
                (new_hashed_password, user_id)
            )
            conn.commit()
        return jsonify({'message': '密码修改成功，请重新登录'})
    finally:
        conn.close()


if __name__ == '__main__':
    app.run(debug=True, port=5000)