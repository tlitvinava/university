-- Финальная версия: Генерация полного DDL скрипта
-- Версия 3.0: Полный скрипт миграции + удаление лишних объектов

CREATE OR REPLACE PACKAGE schema_compare_final AS
    -- Типы для хранения результатов миграции
    TYPE t_migration_rec IS RECORD (
        object_name VARCHAR2(100),
        object_type VARCHAR2(50),
        action VARCHAR2(20),
        ddl_script CLOB,
        execution_order NUMBER
    );
    
    TYPE t_migration_list IS TABLE OF t_migration_rec INDEX BY PLS_INTEGER;
    
    -- Генерация полного скрипта миграции
    FUNCTION generate_migration_script(
        p_dev_schema VARCHAR2,
        p_prod_schema VARCHAR2,
        p_include_drop BOOLEAN DEFAULT TRUE
    ) RETURN CLOB;
    
    -- Генерация скрипта обновления (только CREATE/ALTER)
    FUNCTION generate_update_script(
        p_dev_schema VARCHAR2,
        p_prod_schema VARCHAR2
    ) RETURN CLOB;
    
    -- Генерация скрипта удаления объектов
    FUNCTION generate_drop_script(
        p_dev_schema VARCHAR2,
        p_prod_schema VARCHAR2
    ) RETURN CLOB;
    
    -- Основная процедура - вывод полного отчета
    PROCEDURE generate_full_report(
        p_dev_schema VARCHAR2,
        p_prod_schema VARCHAR2
    );
    
    -- Сохранение скрипта в файл (через DIRECTORY)
    PROCEDURE save_script_to_file(
        p_script CLOB,
        p_filename VARCHAR2,
        p_directory VARCHAR2 DEFAULT 'DATA_PUMP_DIR'
    );
    
    -- Генерация скрипта для последовательностей
    FUNCTION generate_sequence_ddl(p_schema VARCHAR2, p_sequence_name VARCHAR2) RETURN CLOB;
    
    -- Сравнение последовательностей
    FUNCTION compare_sequences(p_dev_schema VARCHAR2, p_prod_schema VARCHAR2) 
        RETURN t_migration_list;
    
END schema_compare_final;
/

CREATE OR REPLACE PACKAGE BODY schema_compare_final AS

    -- Генерация DDL для последовательности
    FUNCTION generate_sequence_ddl(p_schema VARCHAR2, p_sequence_name VARCHAR2) RETURN CLOB IS
        v_ddl CLOB;
    BEGIN
        FOR rec IN (
            SELECT sequence_name, min_value, max_value, increment_by,
                   cycle_flag, order_flag, cache_size, last_number
            FROM all_sequences
            WHERE sequence_owner = UPPER(p_schema)
              AND sequence_name = UPPER(p_sequence_name)
        ) LOOP
            v_ddl := 'CREATE SEQUENCE ' || UPPER(p_sequence_name) || 
                     ' START WITH ' || rec.last_number ||
                     ' INCREMENT BY ' || rec.increment_by ||
                     ' MINVALUE ' || NVL(TO_CHAR(rec.min_value), 'NOMINVALUE') ||
                     ' MAXVALUE ' || NVL(TO_CHAR(rec.max_value), 'NOMAXVALUE') ||
                     CASE WHEN rec.cache_size > 0 THEN ' CACHE ' || rec.cache_size 
                          ELSE ' NOCACHE' END ||
                     CASE WHEN rec.cycle_flag = 'Y' THEN ' CYCLE' ELSE ' NOCYCLE' END ||
                     CASE WHEN rec.order_flag = 'Y' THEN ' ORDER' ELSE ' NOORDER' END || ';';
        END LOOP;
        RETURN v_ddl;
    END;

    -- Проверка существования последовательности
    FUNCTION sequence_exists(p_schema VARCHAR2, p_sequence_name VARCHAR2) RETURN BOOLEAN IS
        v_count NUMBER;
    BEGIN
        SELECT COUNT(*) INTO v_count
        FROM all_sequences
        WHERE sequence_owner = UPPER(p_schema)
          AND sequence_name = UPPER(p_sequence_name);
        RETURN v_count > 0;
    END;

    -- Сравнение последовательностей
    FUNCTION compare_sequences(p_dev_schema VARCHAR2, p_prod_schema VARCHAR2)
        RETURN t_migration_list IS
        v_result t_migration_list;
        v_idx NUMBER := 0;
    BEGIN
        FOR rec IN (
            SELECT sequence_name
            FROM all_sequences
            WHERE sequence_owner = UPPER(p_dev_schema)
        ) LOOP
            IF NOT sequence_exists(p_prod_schema, rec.sequence_name) THEN
                v_idx := v_idx + 1;
                v_result(v_idx).object_name := rec.sequence_name;
                v_result(v_idx).object_type := 'SEQUENCE';
                v_result(v_idx).action := 'CREATE';
                v_result(v_idx).ddl_script := generate_sequence_ddl(p_dev_schema, rec.sequence_name);
                v_result(v_idx).execution_order := 1;
            END IF;
        END LOOP;
        
        FOR rec IN (
            SELECT sequence_name
            FROM all_sequences
            WHERE sequence_owner = UPPER(p_prod_schema)
        ) LOOP
            IF NOT sequence_exists(p_dev_schema, rec.sequence_name) THEN
                v_idx := v_idx + 1;
                v_result(v_idx).object_name := rec.sequence_name;
                v_result(v_idx).object_type := 'SEQUENCE';
                v_result(v_idx).action := 'DROP';
                v_result(v_idx).ddl_script := 'DROP SEQUENCE ' || rec.sequence_name || ';';
                v_result(v_idx).execution_order := 100;
            END IF;
        END LOOP;
        
        RETURN v_result;
    END;

    -- Генерация скрипта обновления (только CREATE/ALTER)
    FUNCTION generate_update_script(
        p_dev_schema VARCHAR2,
        p_prod_schema VARCHAR2
    ) RETURN CLOB IS
        v_script CLOB;
        v_table_diff schema_compare.t_table_list;
        v_obj_diff schema_compare_v2.t_object_list;
    BEGIN
        v_script := v_script || '-- ========================================' || CHR(10);
        v_script := v_script || '-- Скрипт обновления схемы PROD' || CHR(10);
        v_script := v_script || '-- Из: ' || p_dev_schema || ' В: ' || p_prod_schema || CHR(10);
        v_script := v_script || '-- Дата: ' || TO_CHAR(SYSDATE, 'YYYY-MM-DD HH24:MI:SS') || CHR(10);
        v_script := v_script || '-- ========================================' || CHR(10) || CHR(10);
        
        -- Таблицы - сначала создаем новые
        v_script := v_script || '-- ========================================' || CHR(10);
        v_script := v_script || '-- СОЗДАНИЕ НОВЫХ ТАБЛИЦ' || CHR(10);
        v_script := v_script || '-- ========================================' || CHR(10);
        
        v_table_diff := schema_compare.get_table_diff(p_dev_schema, p_prod_schema);
        
        FOR i IN 1..v_table_diff.COUNT LOOP
            IF v_table_diff(i).difference_type = 'MISSING_IN_PROD' THEN
                v_script := v_script || CHR(10) || '-- Таблица: ' || v_table_diff(i).table_name || CHR(10);
                v_script := v_script || v_table_diff(i).ddl_script || CHR(10);
            END IF;
        END LOOP;
        
        -- Изменение существующих таблиц
        v_script := v_script || CHR(10) || '-- ========================================' || CHR(10);
        v_script := v_script || '-- ИЗМЕНЕНИЕ СУЩЕСТВУЮЩИХ ТАБЛИЦ' || CHR(10);
        v_script := v_script || '-- ========================================' || CHR(10);
        
        FOR i IN 1..v_table_diff.COUNT LOOP
            IF v_table_diff(i).difference_type = 'STRUCTURE_DIFF' THEN
                v_script := v_script || CHR(10) || '-- Таблица: ' || v_table_diff(i).table_name || CHR(10);
                v_script := v_script || v_table_diff(i).ddl_script || CHR(10);
            END IF;
        END LOOP;
        
        -- Процедуры
        v_script := v_script || CHR(10) || '-- ========================================' || CHR(10);
        v_script := v_script || '-- ПРОЦЕДУРЫ' || CHR(10);
        v_script := v_script || '-- ========================================' || CHR(10);
        
        v_obj_diff := schema_compare_v2.compare_objects_by_type(p_dev_schema, p_prod_schema, 'PROCEDURE');
        FOR i IN 1..v_obj_diff.COUNT LOOP
            IF v_obj_diff(i).difference_type IN ('MISSING_IN_PROD', 'CODE_DIFF') THEN
                v_script := v_script || CHR(10) || '-- Процедура: ' || v_obj_diff(i).object_name || CHR(10);
                v_script := v_script || 'CREATE OR REPLACE ' || v_obj_diff(i).ddl_script || CHR(10);
            END IF;
        END LOOP;
        
        -- Функции
        v_script := v_script || CHR(10) || '-- ========================================' || CHR(10);
        v_script := v_script || '-- ФУНКЦИИ' || CHR(10);
        v_script := v_script || '-- ========================================' || CHR(10);
        
        v_obj_diff := schema_compare_v2.compare_objects_by_type(p_dev_schema, p_prod_schema, 'FUNCTION');
        FOR i IN 1..v_obj_diff.COUNT LOOP
            IF v_obj_diff(i).difference_type IN ('MISSING_IN_PROD', 'CODE_DIFF') THEN
                v_script := v_script || CHR(10) || '-- Функция: ' || v_obj_diff(i).object_name || CHR(10);
                v_script := v_script || 'CREATE OR REPLACE ' || v_obj_diff(i).ddl_script || CHR(10);
            END IF;
        END LOOP;
        
        -- Пакеты
        v_script := v_script || CHR(10) || '-- ========================================' || CHR(10);
        v_script := v_script || '-- ПАКЕТЫ' || CHR(10);
        v_script := v_script || '-- ========================================' || CHR(10);
        
        v_obj_diff := schema_compare_v2.compare_objects_by_type(p_dev_schema, p_prod_schema, 'PACKAGE');
        FOR i IN 1..v_obj_diff.COUNT LOOP
            IF v_obj_diff(i).difference_type IN ('MISSING_IN_PROD', 'CODE_DIFF') THEN
                v_script := v_script || CHR(10) || '-- Пакет: ' || v_obj_diff(i).object_name || CHR(10);
                v_script := v_script || 'CREATE OR REPLACE ' || v_obj_diff(i).ddl_script || CHR(10);
            END IF;
        END LOOP;
        
        -- Индексы
        v_script := v_script || CHR(10) || '-- ========================================' || CHR(10);
        v_script := v_script || '-- ИНДЕКСЫ' || CHR(10);
        v_script := v_script || '-- ========================================' || CHR(10);
        
        v_obj_diff := schema_compare_v2.compare_objects_by_type(p_dev_schema, p_prod_schema, 'INDEX');
        FOR i IN 1..v_obj_diff.COUNT LOOP
            IF v_obj_diff(i).difference_type = 'MISSING_IN_PROD' THEN
                v_script := v_script || CHR(10) || '-- Индекс: ' || v_obj_diff(i).object_name || CHR(10);
                v_script := v_script || v_obj_diff(i).ddl_script || CHR(10);
            END IF;
        END LOOP;
        
        -- Последовательности
        v_script := v_script || CHR(10) || '-- ========================================' || CHR(10);
        v_script := v_script || '-- ПОСЛЕДОВАТЕЛЬНОСТИ' || CHR(10);
        v_script := v_script || '-- ========================================' || CHR(10);
        
        DECLARE
            v_seq_diff t_migration_list;
        BEGIN
            v_seq_diff := compare_sequences(p_dev_schema, p_prod_schema);
            FOR i IN 1..v_seq_diff.COUNT LOOP
                IF v_seq_diff(i).action = 'CREATE' THEN
                    v_script := v_script || CHR(10) || '-- Последовательность: ' || v_seq_diff(i).object_name || CHR(10);
                    v_script := v_script || v_seq_diff(i).ddl_script || CHR(10);
                END IF;
            END LOOP;
        END;
        
        v_script := v_script || CHR(10) || CHR(10) || '-- Конец скрипта обновления';
        
        RETURN v_script;
    END;

    -- Генерация скрипта удаления объектов
    FUNCTION generate_drop_script(
        p_dev_schema VARCHAR2,
        p_prod_schema VARCHAR2
    ) RETURN CLOB IS
        v_script CLOB;
        v_obj_diff schema_compare_v2.t_object_list;
    BEGIN
        v_script := v_script || '-- ========================================' || CHR(10);
        v_script := v_script || '-- Скрипт удаления объектов из PROD' || CHR(10);
        v_script := v_script || '-- Объекты есть в ' || p_prod_schema || ' но нет в ' || p_dev_schema || CHR(10);
        v_script := v_script || '-- Дата: ' || TO_CHAR(SYSDATE, 'YYYY-MM-DD HH24:MI:SS') || CHR(10);
        v_script := v_script || '-- ВНИМАНИЕ: Удаление производится в обратном порядке зависимостей!' || CHR(10);
        v_script := v_script || '-- ========================================' || CHR(10) || CHR(10);
        
        -- Удаление индексов (сначала)
        v_script := v_script || '-- ========================================' || CHR(10);
        v_script := v_script || '-- УДАЛЕНИЕ ИНДЕКСОВ' || CHR(10);
        v_script := v_script || '-- ========================================' || CHR(10);
        
        v_obj_diff := schema_compare_v2.compare_objects_by_type(p_dev_schema, p_prod_schema, 'INDEX');
        FOR i IN 1..v_obj_diff.COUNT LOOP
            IF v_obj_diff(i).difference_type = 'MISSING_IN_DEV' THEN
                v_script := v_script || v_obj_diff(i).ddl_script || CHR(10);
            END IF;
        END LOOP;
        
        -- Удаление пакетов
        v_script := v_script || CHR(10) || '-- ========================================' || CHR(10);
        v_script := v_script || '-- УДАЛЕНИЕ ПАКЕТОВ' || CHR(10);
        v_script := v_script || '-- ========================================' || CHR(10);
        
        v_obj_diff := schema_compare_v2.compare_objects_by_type(p_dev_schema, p_prod_schema, 'PACKAGE');
        FOR i IN 1..v_obj_diff.COUNT LOOP
            IF v_obj_diff(i).difference_type = 'MISSING_IN_DEV' THEN
                v_script := v_script || v_obj_diff(i).ddl_script || CHR(10);
            END IF;
        END LOOP;
        
        -- Удаление процедур и функций
        v_script := v_script || CHR(10) || '-- ========================================' || CHR(10);
        v_script := v_script || '-- УДАЛЕНИЕ ПРОЦЕДУР И ФУНКЦИЙ' || CHR(10);
        v_script := v_script || '-- ========================================' || CHR(10);
        
        v_obj_diff := schema_compare_v2.compare_objects_by_type(p_dev_schema, p_prod_schema, 'PROCEDURE');
        FOR i IN 1..v_obj_diff.COUNT LOOP
            IF v_obj_diff(i).difference_type = 'MISSING_IN_DEV' THEN
                v_script := v_script || v_obj_diff(i).ddl_script || CHR(10);
            END IF;
        END LOOP;
        
        v_obj_diff := schema_compare_v2.compare_objects_by_type(p_dev_schema, p_prod_schema, 'FUNCTION');
        FOR i IN 1..v_obj_diff.COUNT LOOP
            IF v_obj_diff(i).difference_type = 'MISSING_IN_DEV' THEN
                v_script := v_script || v_obj_diff(i).ddl_script || CHR(10);
            END IF;
        END LOOP;
        
        -- Удаление таблиц (в последнюю очередь - из-за FK)
        v_script := v_script || CHR(10) || '-- ========================================' || CHR(10);
        v_script := v_script || '-- УДАЛЕНИЕ ТАБЛИЦ' || CHR(10);
        v_script := v_script || '-- ВНИМАНЕ: Таблицы удаляются после всех зависимых объектов!' || CHR(10);
        v_script := v_script || '-- ========================================' || CHR(10);
        
        DECLARE
            v_table_diff schema_compare.t_table_list;
        BEGIN
            v_table_diff := schema_compare.get_table_diff(p_dev_schema, p_prod_schema);
            FOR i IN 1..v_table_diff.COUNT LOOP
                IF v_table_diff(i).difference_type = 'MISSING_IN_DEV' THEN
                    v_script := v_script || v_table_diff(i).ddl_script || CHR(10);
                END IF;
            END LOOP;
        END;
        
        -- Удаление последовательностей
        v_script := v_script || CHR(10) || '-- ========================================' || CHR(10);
        v_script := v_script || '-- УДАЛЕНИЕ ПОСЛЕДОВАТЕЛЬНОСТЕЙ' || CHR(10);
        v_script := v_script || '-- ========================================' || CHR(10);
        
        DECLARE
            v_seq_diff t_migration_list;
        BEGIN
            v_seq_diff := compare_sequences(p_dev_schema, p_prod_schema);
            FOR i IN 1..v_seq_diff.COUNT LOOP
                IF v_seq_diff(i).action = 'DROP' THEN
                    v_script := v_script || v_seq_diff(i).ddl_script || CHR(10);
                END IF;
            END LOOP;
        END;
        
        v_script := v_script || CHR(10) || CHR(10) || '-- Конец скрипта удаления';
        
        RETURN v_script;
    END;

    -- Генерация полного скрипта миграции
    FUNCTION generate_migration_script(
        p_dev_schema VARCHAR2,
        p_prod_schema VARCHAR2,
        p_include_drop BOOLEAN DEFAULT TRUE
    ) RETURN CLOB IS
        v_script CLOB;
    BEGIN
        v_script := generate_update_script(p_dev_schema, p_prod_schema);
        
        IF p_include_drop THEN
            v_script := v_script || CHR(10) || CHR(10) || 
                        '------------------------------------------------------------' || CHR(10) ||
                        CHR(10) || generate_drop_script(p_dev_schema, p_prod_schema);
        END IF;
        
        RETURN v_script;
    END;

    -- Основная процедура - вывод полного отчета
    PROCEDURE generate_full_report(
        p_dev_schema VARCHAR2,
        p_prod_schema VARCHAR2
    ) IS
        v_script CLOB;
    BEGIN
        DBMS_OUTPUT.PUT_LINE('========================================');
        DBMS_OUTPUT.PUT_LINE('ПОЛНЫЙ ОТЧЕТ ПО СРАВНЕНИЮ СХЕМ');
        DBMS_OUTPUT.PUT_LINE(p_dev_schema || ' vs ' || p_prod_schema);
        DBMS_OUTPUT.PUT_LINE('========================================');
        
        -- Проверка циклических зависимостей
        DECLARE
            v_cycles VARCHAR2(4000);
        BEGIN
            v_cycles := schema_compare.check_circular_refs(p_dev_schema);
            IF v_cycles != 'NO_CYCLES' THEN
                DBMS_OUTPUT.PUT_LINE('');
                DBMS_OUTPUT.PUT_LINE('!!! ВНИМАНИЕ: ЦИКЛИЧЕСКИЕ ЗАВИСИМОСТИ !!!');
                DBMS_OUTPUT.PUT_LINE(v_cycles);
            END IF;
        END;
        
        -- Порядок создания таблиц
        DBMS_OUTPUT.PUT_LINE('');
        DBMS_OUTPUT.PUT_LINE('--- Порядок создания таблиц ---');
        DECLARE
            v_order sys.odcivarchar2list;
        BEGIN
            v_order := schema_compare.get_creation_order(p_dev_schema);
            FOR i IN 1..v_order.COUNT LOOP
                DBMS_OUTPUT.PUT_LINE(i || '. ' || v_order(i));
            END LOOP;
        END;
        
        -- Вызов полного сравнения
        DBMS_OUTPUT.PUT_LINE('');
        DBMS_OUTPUT.PUT_LINE('--- Детализация по всем объектам ---');
        schema_compare_v2.compare_all_objects(p_dev_schema, p_prod_schema);
        
        DBMS_OUTPUT.PUT_LINE('');
        DBMS_OUTPUT.PUT_LINE('========================================');
        DBMS_OUTPUT.PUT_LINE('Для получения скриптов используйте:');
        DBMS_OUTPUT.PUT_LINE('SELECT schema_compare_final.generate_update_script(''DEV'', ''PROD'') FROM dual;');
        DBMS_OUTPUT.PUT_LINE('SELECT schema_compare_final.generate_drop_script(''DEV'', ''PROD'') FROM dual;');
        DBMS_OUTPUT.PUT_LINE('SELECT schema_compare_final.generate_migration_script(''DEV'', ''PROD'') FROM dual;');
        DBMS_OUTPUT.PUT_LINE('========================================');
    END;

    -- Сохранение скрипта в файл
    PROCEDURE save_script_to_file(
        p_script CLOB,
        p_filename VARCHAR2,
        p_directory VARCHAR2 DEFAULT 'DATA_PUMP_DIR'
    ) IS
        v_file UTL_FILE.FILE_TYPE;
    BEGIN
        v_file := UTL_FILE.FOPEN(p_directory, p_filename, 'W');
        UTL_FILE.PUT_LINE(v_file, p_script);
        UTL_FILE.FCLOSE(v_file);
    EXCEPTION
        WHEN OTHERS THEN
            IF UTL_FILE.IS_OPEN(v_file) THEN
                UTL_FILE.FCLOSE(v_file);
            END IF;
            RAISE_APPLICATION_ERROR(-20001, 'Ошибка записи файла: ' || SQLERRM);
    END;

END schema_compare_final;
/

-- Примеры использования:

-- 1. Вывод полного отчета
-- SET SERVEROUTPUT ON SIZE UNLIMITED
-- EXEC schema_compare_final.generate_full_report('DEV', 'PROD');

-- 2. Получение скрипта обновления
-- SELECT schema_compare_final.generate_update_script('DEV', 'PROD') FROM dual;

-- 3. Получение скрипта удаления
-- SELECT schema_compare_final.generate_drop_script('DEV', 'PROD') FROM dual;

-- 4. Полный скрипт миграции
-- SELECT schema_compare_final.generate_migration_script('DEV', 'PROD') FROM dual;
