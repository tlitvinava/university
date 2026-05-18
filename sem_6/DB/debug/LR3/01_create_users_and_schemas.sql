-- Создание пользователей и схем для лабораторной работы №3
-- Работа со схемами данных

-- Удаление существующих пользователей (если есть)
BEGIN
    EXECUTE IMMEDIATE 'DROP USER dev CASCADE';
EXCEPTION
    WHEN OTHERS THEN
        IF SQLCODE != -1918 THEN
            RAISE;
        END IF;
END;
/

BEGIN
    EXECUTE IMMEDIATE 'DROP USER prod CASCADE';
EXCEPTION
    WHEN OTHERS THEN
        IF SQLCODE != -1918 THEN
            RAISE;
        END IF;
END;
/

-- Создание пользователя DEV (схема для разработки)
CREATE USER dev IDENTIFIED BY dev123
DEFAULT TABLESPACE USERS
TEMPORARY TABLESPACE TEMP
QUOTA UNLIMITED ON USERS;

GRANT CONNECT, RESOURCE TO dev;

-- Создание пользователя PROD (промышленная схема)
CREATE USER prod IDENTIFIED BY prod123
DEFAULT TABLESPACE USERS
TEMPORARY TABLESPACE TEMP
QUOTA UNLIMITED ON USERS;

GRANT CONNECT, RESOURCE TO prod;

-- Создание таблиц в схеме DEV
ALTER SESSION SET CURRENT_SCHEMA = dev;

-- Таблица групп (родительская)
CREATE TABLE groups (
    group_id NUMBER PRIMARY KEY,
    group_name VARCHAR2(100) NOT NULL,
    created_date DATE DEFAULT SYSDATE
);

-- Таблица студентов (ссылается на groups)
CREATE TABLE students (
    student_id NUMBER PRIMARY KEY,
    first_name VARCHAR2(50) NOT NULL,
    last_name VARCHAR2(50) NOT NULL,
    group_id NUMBER REFERENCES groups(group_id),
    birth_date DATE,
    email VARCHAR2(100)
);

-- Таблица предметов
CREATE TABLE subjects (
    subject_id NUMBER PRIMARY KEY,
    subject_name VARCHAR2(100) NOT NULL,
    credits NUMBER DEFAULT 3
);

-- Таблица оценок (ссылается на students и subjects)
CREATE TABLE grades (
    grade_id NUMBER PRIMARY KEY,
    student_id NUMBER REFERENCES students(student_id),
    subject_id NUMBER REFERENCES subjects(subject_id),
    grade NUMBER(2) CHECK (grade BETWEEN 2 AND 5),
    exam_date DATE
);

-- Таблица преподавателей
CREATE TABLE teachers (
    teacher_id NUMBER PRIMARY KEY,
    first_name VARCHAR2(50) NOT NULL,
    last_name VARCHAR2(50) NOT NULL,
    subject_id NUMBER REFERENCES subjects(subject_id)
);

-- Таблица аудиторий
CREATE TABLE rooms (
    room_id NUMBER PRIMARY KEY,
    room_number VARCHAR2(20) NOT NULL,
    capacity NUMBER DEFAULT 30,
    building VARCHAR2(50)
);

-- Создание индексов в схеме DEV
CREATE INDEX idx_students_group ON students(group_id);
CREATE INDEX idx_grades_student ON grades(student_id);
CREATE INDEX idx_grades_subject ON grades(subject_id);

-- Создание последовательностей в схеме DEV
CREATE SEQUENCE seq_groups;
CREATE SEQUENCE seq_students;
CREATE SEQUENCE seq_subjects;
CREATE SEQUENCE seq_grades;
CREATE SEQUENCE seq_teachers;
CREATE SEQUENCE seq_rooms;

-- Создание процедуры в схеме DEV
CREATE OR REPLACE PROCEDURE dev.insert_student(
    p_first_name IN VARCHAR2,
    p_last_name IN VARCHAR2,
    p_group_id IN NUMBER
) AS
BEGIN
    INSERT INTO students (student_id, first_name, last_name, group_id)
    VALUES (seq_students.NEXTVAL, p_first_name, p_last_name, p_group_id);
    COMMIT;
END;
/

-- Создание функции в схеме DEV
CREATE OR REPLACE FUNCTION dev.get_student_count(p_group_id IN NUMBER)
RETURN NUMBER AS
    v_count NUMBER;
BEGIN
    SELECT COUNT(*) INTO v_count
    FROM students
    WHERE group_id = p_group_id;
    RETURN v_count;
END;
/

-- Создание пакета в схеме DEV
CREATE OR REPLACE PACKAGE dev.student_pkg AS
    PROCEDURE add_student(p_first_name VARCHAR2, p_last_name VARCHAR2, p_group_id NUMBER);
    FUNCTION get_count(p_group_id NUMBER) RETURN NUMBER;
END student_pkg;
/

CREATE OR REPLACE PACKAGE BODY dev.student_pkg AS
    PROCEDURE add_student(p_first_name VARCHAR2, p_last_name VARCHAR2, p_group_id NUMBER) IS
    BEGIN
        INSERT INTO students (student_id, first_name, last_name, group_id)
        VALUES (seq_students.NEXTVAL, p_first_name, p_last_name, p_group_id);
        COMMIT;
    END;
    
    FUNCTION get_count(p_group_id NUMBER) RETURN NUMBER IS
        v_count NUMBER;
    BEGIN
        SELECT COUNT(*) INTO v_count FROM students WHERE group_id = p_group_id;
        RETURN v_count;
    END;
END student_pkg;
/

-- Заполнение тестовыми данными в схему DEV
INSERT INTO groups VALUES (seq_groups.NEXTVAL, 'Group A-101', SYSDATE);
INSERT INTO groups VALUES (seq_groups.NEXTVAL, 'Group B-201', SYSDATE);
INSERT INTO groups VALUES (seq_groups.NEXTVAL, 'Group C-301', SYSDATE);

INSERT INTO students VALUES (seq_students.NEXTVAL, 'Ivan', 'Petrov', 1, TO_DATE('2000-01-15', 'YYYY-MM-DD'), 'ivan.petrov@mail.ru');
INSERT INTO students VALUES (seq_students.NEXTVAL, 'Anna', 'Ivanova', 1, TO_DATE('2001-03-20', 'YYYY-MM-DD'), 'anna.ivanova@mail.ru');
INSERT INTO students VALUES (seq_students.NEXTVAL, 'Petr', 'Sidorov', 2, TO_DATE('2000-07-10', 'YYYY-MM-DD'), 'petr.sidorov@mail.ru');

INSERT INTO subjects VALUES (seq_subjects.NEXTVAL, 'Database Systems', 5);
INSERT INTO subjects VALUES (seq_subjects.NEXTVAL, 'Algorithms', 4);
INSERT INTO subjects VALUES (seq_subjects.NEXTVAL, 'Data Structures', 4);

INSERT INTO grades VALUES (seq_grades.NEXTVAL, 1, 1, 5, TO_DATE('2024-01-15', 'YYYY-MM-DD'));
INSERT INTO grades VALUES (seq_grades.NEXTVAL, 1, 2, 4, TO_DATE('2024-01-20', 'YYYY-MM-DD'));
INSERT INTO grades VALUES (seq_grades.NEXTVAL, 2, 1, 5, TO_DATE('2024-01-15', 'YYYY-MM-DD'));

INSERT INTO teachers VALUES (seq_teachers.NEXTVAL, 'Alex', 'Smirnov', 1);
INSERT INTO teachers VALUES (seq_teachers.NEXTVAL, 'Maria', 'Kuznetsova', 2);

INSERT INTO rooms VALUES (seq_rooms.NEXTVAL, '101', 30, 'Building A');
INSERT INTO roomS VALUES (seq_rooms.NEXTVAL, '201', 25, 'Building A');
INSERT INTO rooms VALUES (seq_rooms.NEXTVAL, '301', 40, 'Building B');

COMMIT;

-- Создание таблиц в схеме PROD (частично отличается от DEV)
ALTER SESSION SET CURRENT_SCHEMA = prod;

-- Таблица групп (такая же как в DEV)
CREATE TABLE groups (
    group_id NUMBER PRIMARY KEY,
    group_name VARCHAR2(100) NOT NULL,
    created_date DATE DEFAULT SYSDATE
);

-- Таблица студентов (отличается - нет поля email)
CREATE TABLE students (
    student_id NUMBER PRIMARY KEY,
    first_name VARCHAR2(50) NOT NULL,
    last_name VARCHAR2(50) NOT NULL,
    group_id NUMBER REFERENCES groups(group_id),
    birth_date DATE
);

-- Таблица предметов (такая же)
CREATE TABLE subjects (
    subject_id NUMBER PRIMARY KEY,
    subject_name VARCHAR2(100) NOT NULL,
    credits NUMBER DEFAULT 3
);

-- Таблица оценок (такая же)
CREATE TABLE grades (
    grade_id NUMBER PRIMARY KEY,
    student_id NUMBER REFERENCES students(student_id),
    subject_id NUMBER REFERENCES subjects(subject_id),
    grade NUMBER(2) CHECK (grade BETWEEN 2 AND 5),
    exam_date DATE
);

-- Создание индексов в схеме PROD (отличается от DEV)
CREATE INDEX idx_students_group ON students(group_id);

-- Создание последовательностей в схеме PROD
CREATE SEQUENCE seq_groups;
CREATE SEQUENCE seq_students;
CREATE SEQUENCE seq_subjects;
CREATE SEQUENCE seq_grades;
CREATE SEQUENCE seq_teachers;
CREATE SEQUENCE seq_rooms;

-- Заполнение тестовыми данными в схему PROD
INSERT INTO groups VALUES (seq_groups.NEXTVAL, 'Group A-101', SYSDATE);
INSERT INTO groups VALUES (seq_groups.NEXTVAL, 'Group B-201', SYSDATE);

INSERT INTO students VALUES (seq_students.NEXTVAL, 'Ivan', 'Petrov', 1, TO_DATE('2000-01-15', 'YYYY-MM-DD'));

INSERT INTO subjects VALUES (seq_subjects.NEXTVAL, 'Database Systems', 5);
INSERT INTO subjects VALUES (seq_subjects.NEXTVAL, 'Algorithms', 4);

INSERT INTO grades VALUES (seq_grades.NEXTVAL, 1, 1, 4, TO_DATE('2024-01-15', 'YYYY-MM-DD'));

COMMIT;
