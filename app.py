from flask import Flask, render_template, request, redirect, url_for, flash, jsonify
import psycopg2
import os
from datetime import datetime

app = Flask(__name__)
app.secret_key = 'your-secret-key-here-change-in-production'


# Database configuration
def get_db_connection():
    try:
        conn = psycopg2.connect(
            host=os.environ.get('DB_HOST', 'localhost'),
            database=os.environ.get('DB_NAME', 'student'),
            user=os.environ.get('DB_USER', 'postgres'),
            password=os.environ.get('DB_PASSWORD', '@jk3'),
            port=os.environ.get('DB_PORT', '5432')
        )
        return conn
    except Exception as e:
        print(f"Database connection error: {e}")
        return None


@app.route('/')
def index():
    return render_template('base.html')


@app.route('/students')
def students():
    conn = get_db_connection()
    if not conn:
        flash('Database connection failed!', 'error')
        return render_template('base.html', active_tab='students')

    try:
        cur = conn.cursor()
        cur.execute('SELECT * FROM students ORDER BY id;')
        students = cur.fetchall()
        return render_template('base.html', students=students, active_tab='students')
    except Exception as e:
        flash(f'Error loading students: {e}', 'error')
        return render_template('base.html', active_tab='students')
    finally:
        if conn:
            conn.close()


@app.route('/attendance')
def attendance():
    conn = get_db_connection()
    if not conn:
        flash('Database connection failed!', 'error')
        return render_template('base.html', active_tab='attendance')

    try:
        cur = conn.cursor()

        # Get students for dropdown
        cur.execute('SELECT id, name FROM students ORDER BY name;')
        students = cur.fetchall()

        # Get attendance records
        cur.execute('''
            SELECT a.id, s.name, a.date, a.status 
            FROM attendance a 
            JOIN students s ON a.student_id = s.id 
            ORDER BY a.date DESC, s.name;
        ''')
        attendance_records = cur.fetchall()

        return render_template('base.html',
                               students=students,
                               attendance_records=attendance_records,
                               active_tab='attendance')
    except Exception as e:
        flash(f'Error loading attendance: {e}', 'error')
        return render_template('base.html', active_tab='attendance')
    finally:
        if conn:
            conn.close()


@app.route('/add_student', methods=['POST'])
def add_student():
    name = request.form['name']
    roll_number = request.form['roll_number']
    class_name = request.form['class_name']

    conn = get_db_connection()
    if not conn:
        flash('Database connection failed!', 'error')
        return redirect(url_for('students'))

    try:
        cur = conn.cursor()
        cur.execute(
            'INSERT INTO students (name, roll_number, class_name) VALUES (%s, %s, %s)',
            (name, roll_number, class_name)
        )
        conn.commit()
        flash('Student added successfully!', 'success')
    except Exception as e:
        flash(f'Error adding student: {e}', 'error')
    finally:
        if conn:
            conn.close()

    return redirect(url_for('students'))


@app.route('/mark_attendance', methods=['POST'])
def mark_attendance():
    student_id = request.form['student_id']
    status = request.form['status']
    date = request.form['date'] or datetime.now().strftime('%Y-%m-%d')

    conn = get_db_connection()
    if not conn:
        flash('Database connection failed!', 'error')
        return redirect(url_for('attendance'))

    try:
        cur = conn.cursor()

        # Check if attendance already exists for this student on this date
        cur.execute(
            'SELECT id FROM attendance WHERE student_id = %s AND date = %s',
            (student_id, date)
        )
        existing = cur.fetchone()

        if existing:
            # Update existing record
            cur.execute(
                'UPDATE attendance SET status = %s WHERE id = %s',
                (status, existing[0])
            )
        else:
            # Insert new record
            cur.execute(
                'INSERT INTO attendance (student_id, date, status) VALUES (%s, %s, %s)',
                (student_id, date, status)
            )

        conn.commit()
        flash('Attendance marked successfully!', 'success')
    except Exception as e:
        flash(f'Error marking attendance: {e}', 'error')
    finally:
        if conn:
            conn.close()

    return redirect(url_for('attendance'))


@app.route('/api/attendance_stats')
def attendance_stats():
    conn = get_db_connection()
    if not conn:
        return jsonify({'error': 'Database connection failed'}), 500

    try:
        cur = conn.cursor()

        # Get total students
        cur.execute('SELECT COUNT(*) FROM students;')
        total_students = cur.fetchone()[0]

        # Get today's attendance
        today = datetime.now().strftime('%Y-%m-%d')
        cur.execute('''
            SELECT COUNT(*) FROM attendance 
            WHERE date = %s AND status = 'present';
        ''', (today,))
        present_today = cur.fetchone()[0]

        return jsonify({
            'total_students': total_students,
            'present_today': present_today,
            'absent_today': total_students - present_today
        })
    except Exception as e:
        return jsonify({'error': str(e)}), 500
    finally:
        if conn:
            conn.close()


if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5000)