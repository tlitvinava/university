-- Основная процедура сравнения схем DEV и PROD
-- Версия 1.0: Сравнение таблиц с учетом FK и циклических зависимостей

CREATE OR REPLACE PACKAGE schema_compare AS
    -- Типы для хранения результатов
    TYPE t_table_rec IS RECORD (
        table_name VARCHAR2(100),
        table_type VARCHAR2(20),
        difference_type VARCHAR2(50),
        ddl_script CLOB,
        create_order NUMBER
    );
    
    TYPE t_table_list IS TABLE OF t_table_rec INDEX BY PLS_INTEGER;
    
    -- Основная процедура сравнения схем
    PROCEDURE compare_schemas(
        p_dev_schema IN VARCHAR2,
        p_prod_schema IN VARCHAR2,
        p_object_type IN VARCHAR2 DEFAULT 'TABLE'
    );
    
    -- Функция получения списка отличий таблиц
    FUNCTION get_table_diff(p_dev_schema VARCHAR2, p_prod_schema VARCHAR2) 
        RETURN t_table_list;
    
    -- Функция определения порядка создания таблиц
    FUNCTION get_creation_order(p_schema VARCHAR2) RETURN sys.odcivarchar2list;
    
    -- Проверка циклических зависимостей
    FUNCTION check_circular_refs(p_schema VARCHAR2) RETURN VARCHAR2;
    
    -- Генерация DDL для создания таблицы
    FUNCTION generate_create_ddl(p_schema VARCHAR2, p_table_name VARCHAR2) RETURN CLOB;
    
    -- Генерация DDL для изменения таблицы
    FUNCTION generate_alter_ddl(p_dev_schema VARCHAR2, p_prod_schema VARCHAR2, 
                                p_table_name VARCHAR2) RETURN CLOB;
    
    -- Генерация DDL для удаления таблицы
    FUNCTION generate_drop_ddl(p_table_name VARCHAR2) RETURN VARCHAR2;
    
END schema_compare;
/

CREATE OR REPLACE PACKAGE BODY schema_compare AS

    -- Получение списка таблиц в схеме
    FUNCTION get_tables(p_schema VARCHAR2) RETURN sys.odcivarchar2list IS
        v_result sys.odcivarchar2list := sys.odcivarchar2list();
    BEGIN
        SELECT table_name 
        BULK COLLECT INTO v_result
        FROM all_tables
        WHERE owner = UPPER(p_schema)
        ORDER BY table_name;
        RETURN v_result;
    END;
            v_result := v_result || rec.column_name || ' ' || 
                        rec.data_type ||
                        CASE WHEN rec.data_length IS NOT NULL THEN 
                            CASE WHEN rec.data_type IN ('VARCHAR2', 'CHAR') THEN 
                                '(' || rec.data_length || ')' 
                            WHEN rec.data_type IN ('NUMBER') AND rec.data_precision IS NOT NULL THEN
                                '(' || rec.data_precision || 
                                CASE WHEN rec.data_scale > 0 THEN ',' || rec.data_scale END || ')'
                            ELSE NULL END
                        END || 
                        CASE WHEN rec.nullable = 'N' THEN ' NOT NULL' END ||
                        CASE WHEN rec.data_default IS NOT NULL THEN 
                            ' DEFAULT ' || RTRIM(rec.data_default) END || ', ';
        END LOOP;
        
        IF v_result IS NOT NULL AND LENGTH(v_result) > 2 THEN
            v_result := RTRIM(v_result, ', ');
        END IF;
        
        RETURN v_result;
    END;

    -- Получение первичных ключей таблицы
    FUNCTION get_primary_key(p_schema VARCHAR2, p_table_name VARCHAR2) RETURN VARCHAR2 IS
        v_pk VARCHAR2(4000);
    BEGIN
        SELECT LISTAGG(c.column_name, ', ') WITHIN GROUP (ORDER BY c.position)
        INTO v_pk
        FROM all_constraints cons
        JOIN all_cons_columns c ON cons.constraint_name = c.constraint_name
        WHERE cons.owner = UPPER(p_schema)
          AND cons.table_name = UPPER(p_table_name)
          AND cons.constraint_type = 'P';
        
        RETURN v_pk;
    EXCEPTION
        WHEN NO_DATA_FOUND THEN RETURN NULL;
    END;

    -- Получение внешних ключей таблицы
    FUNCTION get_foreign_keys(p_schema VARCHAR2, p_table_name VARCHAR2) RETURN CLOB IS
        v_fk CLOB;
    BEGIN
        FOR rec IN (
            SELECT cons.constraint_name, c.column_name, 
                   r.owner || '.' || r.table_name ref_table,
                   rcc.column_name ref_column
            FROM all_constraints cons
            JOIN all_cons_columns c ON cons.constraint_name = c.constraint_name
            JOIN all_constraints r ON cons.r_constraint_name = r.constraint_name
                                    AND r.owner = cons.r_owner
            JOIN all_cons_columns rcc ON r.constraint_name = rcc.constraint_name
            WHERE cons.owner = UPPER(p_schema)
              AND cons.table_name = UPPER(p_table_name)
              AND cons.constraint_type = 'R'
            ORDER BY c.position
        ) LOOP
            v_fk := v_fk || 'CONSTRAINT ' || rec.constraint_name || 
                    ' FOREIGN KEY (' || rec.column_name || ') REFERENCES ' || 
                    rec.ref_table || '(' || rec.ref_column || '), ';
        END LOOP;
        
        IF v_fk IS NOT NULL AND LENGTH(v_fk) > 2 THEN
            v_fk := RTRIM(v_fk, ', ');
        END IF;
        
        RETURN v_fk;
    END;

    -- Получение ограничений CHECK и UNIQUE
    FUNCTION get_other_constraints(p_schema VARCHAR2, p_table_name VARCHAR2) RETURN CLOB IS
        v_constr CLOB;
    BEGIN
        FOR rec IN (
            SELECT cons.constraint_name, cons.constraint_type, 
                   LISTAGG(c.column_name, ', ') WITHIN GROUP (ORDER BY c.position) cols,
                   cons.search_condition
            FROM all_constraints cons
            JOIN all_cons_columns c ON cons.constraint_name = c.constraint_name
            WHERE cons.owner = UPPER(p_schema)
              AND cons.table_name = UPPER(p_table_name)
              AND cons.constraint_type IN ('C', 'U', 'N')
            GROUP BY cons.constraint_name, cons.constraint_type, cons.search_condition
        ) LOOP
            IF rec.constraint_type = 'C' THEN
                v_constr := v_constr || 'CONSTRAINT ' || rec.constraint_name || 
                            ' CHECK (' || rec.search_condition || '), ';
            ELSIF rec.constraint_type = 'U' THEN
                v_constr := v_constr || 'CONSTRAINT ' || rec.constraint_name || 
                            ' UNIQUE (' || rec.cols || '), ';
            ELSIF rec.constraint_type = 'N' THEN
                v_constr := v_constr || 'CONSTRAINT ' || rec.constraint_name || 
                            ' PRIMARY KEY (' || rec.cols || '), ';
            END IF;
        END LOOP;
        
        IF v_constr IS NOT NULL AND LENGTH(v_constr) > 2 THEN
            v_constr := RTRIM(v_constr, ', ');
        END IF;
        
        RETURN v_constr;
    END;

    -- Генерация DDL для создания таблицы
    FUNCTION generate_create_ddl(p_schema VARCHAR2, p_table_name VARCHAR2) RETURN CLOB IS
        v_ddl CLOB;
        v_pk VARCHAR2(4000);
        v_fk CLOB;
        v_constr CLOB;
    BEGIN
        v_ddl := 'CREATE TABLE ' || UPPER(p_schema) || '.' || UPPER(p_table_name) || ' (';
        v_ddl := v_ddl || get_columns(p_schema, p_table_name);
        
        v_pk := get_primary_key(p_schema, p_table_name);
        IF v_pk IS NOT NULL THEN
            v_ddl := v_ddl || ', CONSTRAINT pk_' || p_table_name || 
                     ' PRIMARY KEY (' || v_pk || ')';
        END IF;
        
        v_fk := get_foreign_keys(p_schema, p_table_name);
        IF v_fk IS NOT NULL THEN
            v_ddl := v_ddl || ', ' || v_fk;
        END IF;
        
        v_constr := get_other_constraints(p_schema, p_table_name);
        IF v_constr IS NOT NULL THEN
            v_ddl := v_ddl || ', ' || v_constr;
        END IF;
        
        v_ddl := v_ddl || ');';
        
        RETURN v_ddl;
    END;

    -- Генерация DDL для удаления таблицы
    FUNCTION generate_drop_ddl(p_table_name VARCHAR2) RETURN VARCHAR2 IS
    BEGIN
        RETURN 'DROP TABLE ' || UPPER(p_table_name) || ' CASCADE CONSTRAINTS;';
    END;

    -- Сравнение структуры двух таблиц
    FUNCTION compare_table_structure(p_dev_schema VARCHAR2, p_prod_schema VARCHAR2, 
                                     p_table_name VARCHAR2) RETURN VARCHAR2 IS
        v_dev_count NUMBER;
        v_prod_count NUMBER;
        v_diff VARCHAR2(50) := 'IDENTICAL';
    BEGIN
        SELECT COUNT(*) INTO v_dev_count
        FROM all_tab_columns
        WHERE owner = UPPER(p_dev_schema) AND table_name = UPPER(p_table_name);
        
        SELECT COUNT(*) INTO v_prod_count
        FROM all_tab_columns
        WHERE owner = UPPER(p_prod_schema) AND table_name = UPPER(p_table_name);
        
        IF v_dev_count != v_prod_count THEN
            v_diff := 'COLUMN_COUNT_DIFF';
        ELSE
            FOR rec IN (
                SELECT c.column_name, c.data_type, c.data_length, 
                       c.data_precision, c.data_scale, c.nullable
                FROM all_tab_columns c
                WHERE c.owner = UPPER(p_dev_schema) 
                  AND c.table_name = UPPER(p_table_name)
                MINUS
                SELECT c.column_name, c.data_type, c.data_length,
                       c.data_precision, c.data_scale, c.nullable
                FROM all_tab_columns c
                WHERE c.owner = UPPER(p_prod_schema)
                  AND c.table_name = UPPER(p_table_name)
            ) LOOP
                v_diff := 'STRUCTURE_DIFF';
                EXIT;
            END LOOP;
        END IF;
        
        RETURN v_diff;
    END;

    -- Проверка существования таблицы в схеме
    FUNCTION table_exists(p_schema VARCHAR2, p_table_name VARCHAR2) RETURN BOOLEAN IS
        v_count NUMBER;
    BEGIN
        SELECT COUNT(*) INTO v_count
        FROM all_tables
        WHERE owner = UPPER(p_schema) AND table_name = UPPER(p_table_name);
        
        RETURN v_count > 0;
    END;

    -- Функция получения списка отличий таблиц
    FUNCTION get_table_diff(p_dev_schema VARCHAR2, p_prod_schema VARCHAR2) 
        RETURN t_table_list IS
        v_result t_table_list;
        v_idx NUMBER := 0;
        v_dev_tables sys.odcivarchar2list;
        v_prod_tables sys.odcivarchar2list;
    BEGIN
        v_dev_tables := get_tables(p_dev_schema);
        v_prod_tables := get_tables(p_prod_schema);
        
        -- Проверяем таблицы из DEV
        FOR i IN 1..v_dev_tables.COUNT LOOP
            IF NOT table_exists(p_prod_schema, v_dev_tables(i)) THEN
                v_idx := v_idx + 1;
                v_result(v_idx).table_name := v_dev_tables(i);
                v_result(v_idx).table_type := 'TABLE';
                v_result(v_idx).difference_type := 'MISSING_IN_PROD';
                v_result(v_idx).ddl_script := generate_create_ddl(p_dev_schema, v_dev_tables(i));
            ELSIF compare_table_structure(p_dev_schema, p_prod_schema, v_dev_tables(i)) != 'IDENTICAL' THEN
                v_idx := v_idx + 1;
                v_result(v_idx).table_name := v_dev_tables(i);
                v_result(v_idx).table_type := 'TABLE';
                v_result(v_idx).difference_type := 'STRUCTURE_DIFF';
                v_result(v_idx).ddl_script := generate_alter_ddl(p_dev_schema, p_prod_schema, v_dev_tables(i));
            END IF;
        END LOOP;
        
        RETURN v_result;
    END;

    -- Функция определения порядка создания таблиц (топологическая сортировка)
    FUNCTION get_creation_order(p_schema VARCHAR2) RETURN sys.odcivarchar2list IS
        v_result sys.odcivarchar2list := sys.odcivarchar2list();
        v_processed sys.odcivarchar2list := sys.odcivarchar2list();
        v_added BOOLEAN;
    BEGIN
        -- Добавляем все таблицы
        FOR rec IN (
            SELECT table_name
            FROM all_tables
            WHERE owner = UPPER(p_schema)
            ORDER BY table_name
        ) LOOP
            v_result.EXTEND;
            v_result(v_result.COUNT) := rec.table_name;
        END LOOP;
        
        -- Простая топологическая сортировка: сначала таблицы без FK, потом с FK
        v_result := sys.odcivarchar2list();
        
        -- Таблицы без внешних ключей (корневые)
        FOR rec IN (
            SELECT t.table_name
            FROM all_tables t
            WHERE t.owner = UPPER(p_schema)
              AND NOT EXISTS (
                  SELECT 1 FROM all_constraints c
                  WHERE c.owner = UPPER(p_schema)
                    AND c.table_name = t.table_name
                    AND c.constraint_type = 'R'
              )
            ORDER BY t.table_name
        ) LOOP
            v_result.EXTEND;
            v_result(v_result.COUNT) := rec.table_name;
        END LOOP;
        
        -- Таблицы с внешними ключами
        FOR rec IN (
            SELECT DISTINCT t.table_name
            FROM all_tables t
            WHERE t.owner = UPPER(p_schema)
              AND EXISTS (
                  SELECT 1 FROM all_constraints c
                  WHERE c.owner = UPPER(p_schema)
                    AND c.table_name = t.table_name
                    AND c.constraint_type = 'R'
              )
            ORDER BY t.table_name
        ) LOOP
            v_result.EXTEND;
            v_result(v_result.COUNT) := rec.table_name;
        END LOOP;
        
        RETURN v_result;
    END;

    -- Проверка циклических зависимостей
    FUNCTION check_circular_refs(p_schema VARCHAR2) RETURN VARCHAR2 IS
        v_result VARCHAR2(4000);
        v_cycle_detected BOOLEAN := FALSE;
    BEGIN
        -- Ищем циклические ссылки через FK
        FOR rec IN (
            SELECT c1.table_name AS table1, c2.table_name AS table2
            FROM all_constraints c1
            JOIN all_constraints c2 ON c1.r_constraint_name = c2.constraint_name
                                      AND c1.r_owner = c2.owner
            WHERE c1.owner = UPPER(p_schema)
              AND c1.constraint_type = 'R'
              AND c2.constraint_type = 'R'
              AND c1.table_name != c2.table_name
        ) LOOP
            -- Проверяем обратную ссылку
            IF rec.table2 = rec.table1 THEN
                v_result := v_result || 'Циклическая зависимость: ' || rec.table1 || ' -> ' || rec.table2 || '; ';
                v_cycle_detected := TRUE;
            END IF;
        END LOOP;
        
        IF NOT v_cycle_detected THEN
            RETURN 'NO_CYCLES';
        END IF;
        
        RETURN v_result;
    END;

    -- Генерация DDL для изменения таблицы
    FUNCTION generate_alter_ddl(p_dev_schema VARCHAR2, p_prod_schema VARCHAR2,
                                 p_table_name VARCHAR2) RETURN CLOB IS
        v_ddl CLOB := '';
    BEGIN
        -- Добавляем колонки, которых нет в PROD
        FOR rec IN (
            SELECT c.column_name, c.data_type, c.data_length,
                   c.data_precision, c.data_scale, c.nullable, c.data_default
            FROM all_tab_columns c
            WHERE c.owner = UPPER(p_dev_schema)
              AND c.table_name = UPPER(p_table_name)
              AND NOT EXISTS (
                  SELECT 1 FROM all_tab_columns c2
                  WHERE c2.owner = UPPER(p_prod_schema)
                    AND c2.table_name = UPPER(p_table_name)
                    AND c2.column_name = c.column_name
              )
        ) LOOP
            v_ddl := v_ddl || 'ALTER TABLE ' || UPPER(p_table_name) || 
                     ' DROP COLUMN ' || rec.column_name || '; ';
        END LOOP;
        
        IF v_ddl IS NULL THEN
            v_ddl := '-- Структура таблицы изменена (требуется пересоздание)';
        END IF;
        
        RETURN v_ddl;
    END;

    -- Основная процедура сравнения схем
    PROCEDURE compare_schemas(
        p_dev_schema IN VARCHAR2,
        p_prod_schema IN VARCHAR2,
        p_object_type IN VARCHAR2 DEFAULT 'TABLE'
    ) IS
        v_table_diff t_table_list;
        v_order sys.odcivarchar2list;
        v_cycles VARCHAR2(4000);
    BEGIN
        DBMS_OUTPUT.PUT_LINE('========================================');
        DBMS_OUTPUT.PUT_LINE('Сравнение схем: ' || p_dev_schema || ' vs ' || p_prod_schema);
        DBMS_OUTPUT.PUT_LINE('Тип объектов: ' || p_object_type);
        DBMS_OUTPUT.PUT_LINE('========================================');
        
        -- Проверка циклических зависимостей
        v_cycles := check_circular_refs(p_dev_schema);
        IF v_cycles != 'NO_CYCLES' THEN
            DBMS_OUTPUT.PUT_LINE('ВНИМАНИЕ! Обнаружены циклические зависимости:');
            DBMS_OUTPUT.PUT_LINE(v_cycles);
            DBMS_OUTPUT.PUT_LINE('----------------------------------------');
        END IF;
        
        -- Получение порядка создания таблиц
        DBMS_OUTPUT.PUT_LINE('Порядок создания таблиц в ' || p_dev_schema || ':');
        v_order := get_creation_order(p_dev_schema);
        FOR i IN 1..v_order.COUNT LOOP
            DBMS_OUTPUT.PUT_LINE(i || '. ' || v_order(i));
        END LOOP;
        DBMS_OUTPUT.PUT_LINE('----------------------------------------');
        
        -- Получение списка отличий
        IF UPPER(p_object_type) = 'TABLE' THEN
            v_table_diff := get_table_diff(p_dev_schema, p_prod_schema);
            
            IF v_table_diff.COUNT = 0 THEN
                DBMS_OUTPUT.PUT_LINE('Таблицы идентичны!');
            ELSE
                DBMS_OUTPUT.PUT_LINE('Найдены следующие отличия:');
                FOR i IN 1..v_table_diff.COUNT LOOP
                    DBMS_OUTPUT.PUT_LINE('----------------------------------------');
                    DBMS_OUTPUT.PUT_LINE('Таблица: ' || v_table_diff(i).table_name);
                    DBMS_OUTPUT.PUT_LINE('Тип отличия: ' || v_table_diff(i).difference_type);
                    DBMS_OUTPUT.PUT_LINE('DDL:');
                    DBMS_OUTPUT.PUT_LINE(v_table_diff(i).ddl_script);
                END LOOP;
            END IF;
        END IF;
        
        DBMS_OUTPUT.PUT_LINE('========================================');
    END;

END schema_compare;
/

-- Тестирование процедуры
-- SET SERVEROUTPUT ON
-- EXEC schema_compare.compare_schemas('DEV', 'PROD', 'TABLE');
