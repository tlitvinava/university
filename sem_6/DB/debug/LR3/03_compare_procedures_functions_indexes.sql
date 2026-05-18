-- Расширенная процедура сравнения схем
-- Версия 2.0: Сравнение процедур, функций, индексов, пакетов

CREATE OR REPLACE PACKAGE schema_compare_v2 AS
    -- Типы для хранения результатов
    TYPE t_object_rec IS RECORD (
        object_name VARCHAR2(100),
        object_type VARCHAR2(50),
        difference_type VARCHAR2(50),
        ddl_script CLOB,
        source_dev CLOB,
        source_prod CLOB
    );
    
    TYPE t_object_list IS TABLE OF t_object_rec INDEX BY PLS_INTEGER;
    
    -- Основная процедура сравнения всех объектов
    PROCEDURE compare_all_objects(
        p_dev_schema IN VARCHAR2,
        p_prod_schema IN VARCHAR2
    );
    
    -- Получение списка процедур
    FUNCTION get_procedures(p_schema VARCHAR2) RETURN sys.odcivarchar2list;
    
    -- Получение списка функций
    FUNCTION get_functions(p_schema VARCHAR2) RETURN sys.odcivarchar2list;
    
    -- Получение списка пакетов
    FUNCTION get_packages(p_schema VARCHAR2) RETURN sys.odcivarchar2list;
    
    -- Получение списка индексов
    FUNCTION get_indexes(p_schema VARCHAR2) RETURN sys.odcivarchar2list;
    
    -- Получение исходного кода объекта
    FUNCTION get_source_code(p_schema VARCHAR2, p_object_name VARCHAR2, 
                             p_object_type VARCHAR2) RETURN CLOB;
    
    -- Сравнение объектов одного типа
    FUNCTION compare_objects_by_type(p_dev_schema VARCHAR2, p_prod_schema VARCHAR2,
                                     p_object_type VARCHAR2) RETURN t_object_list;
    
    -- Генерация DDL для создания/изменения объекта
    FUNCTION generate_object_ddl(p_schema VARCHAR2, p_object_name VARCHAR2,
                                 p_object_type VARCHAR2) RETURN CLOB;
    
    -- Генерация DDL для удаления объекта
    FUNCTION generate_object_drop_ddl(p_object_name VARCHAR2, 
                                        p_object_type VARCHAR2) RETURN VARCHAR2;
    
    -- Получение текста индекса
    FUNCTION get_index_ddl(p_schema VARCHAR2, p_index_name VARCHAR2) RETURN CLOB;
    
END schema_compare_v2;
/

CREATE OR REPLACE PACKAGE BODY schema_compare_v2 AS

    -- Получение списка процедур
    FUNCTION get_procedures(p_schema VARCHAR2) RETURN sys.odcivarchar2list IS
        v_result sys.odcivarchar2list := sys.odcivarchar2list();
    BEGIN
        SELECT object_name
        BULK COLLECT INTO v_result
        FROM all_procedures
        WHERE owner = UPPER(p_schema)
          AND object_type = 'PROCEDURE'
        ORDER BY object_name;
        RETURN v_result;
    EXCEPTION
        WHEN OTHERS THEN RETURN v_result;
    END;

    -- Получение списка функций
    FUNCTION get_functions(p_schema VARCHAR2) RETURN sys.odcivarchar2list IS
        v_result sys.odcivarchar2list := sys.odcivarchar2list();
    BEGIN
        SELECT object_name
        BULK COLLECT INTO v_result
        FROM all_procedures
        WHERE owner = UPPER(p_schema)
          AND object_type = 'FUNCTION'
        ORDER BY object_name;
        RETURN v_result;
    EXCEPTION
        WHEN OTHERS THEN RETURN v_result;
    END;

    -- Получение списка пакетов
    FUNCTION get_packages(p_schema VARCHAR2) RETURN sys.odcivarchar2list IS
        v_result sys.odcivarchar2list := sys.odcivarchar2list();
    BEGIN
        SELECT DISTINCT object_name
        BULK COLLECT INTO v_result
        FROM all_procedures
        WHERE owner = UPPER(p_schema)
          AND object_type IN ('PACKAGE', 'PACKAGE BODY')
        ORDER BY object_name;
        RETURN v_result;
    EXCEPTION
        WHEN OTHERS THEN RETURN v_result;
    END;

    -- Получение списка индексов
    FUNCTION get_indexes(p_schema VARCHAR2) RETURN sys.odcivarchar2list IS
        v_result sys.odcivarchar2list := sys.odcivarchar2list();
    BEGIN
        SELECT index_name
        BULK COLLECT INTO v_result
        FROM all_indexes
        WHERE owner = UPPER(p_schema)
          AND index_type != 'LOB'
        ORDER BY index_name;
        RETURN v_result;
    EXCEPTION
        WHEN OTHERS THEN RETURN v_result;
    END;

    -- Получение исходного кода объекта
    FUNCTION get_source_code(p_schema VARCHAR2, p_object_name VARCHAR2,
                             p_object_type VARCHAR2) RETURN CLOB IS
        v_result CLOB;
    BEGIN
        FOR rec IN (
            SELECT text
            FROM all_source
            WHERE owner = UPPER(p_schema)
              AND name = UPPER(p_object_name)
              AND type = UPPER(p_object_type)
            ORDER BY line
        ) LOOP
            v_result := v_result || rec.text;
        END LOOP;
        RETURN v_result;
    END;

    -- Генерация DDL для создания/изменения объекта
    FUNCTION generate_object_ddl(p_schema VARCHAR2, p_object_name VARCHAR2,
                                 p_object_type VARCHAR2) RETURN CLOB IS
    BEGIN
        RETURN get_source_code(p_schema, p_object_name, p_object_type);
    END;

    -- Генерация DDL для удаления объекта
    FUNCTION generate_object_drop_ddl(p_object_name VARCHAR2,
                                       p_object_type VARCHAR2) RETURN VARCHAR2 IS
    BEGIN
        CASE UPPER(p_object_type)
            WHEN 'PROCEDURE' THEN
                RETURN 'DROP PROCEDURE ' || UPPER(p_object_name) || ';';
            WHEN 'FUNCTION' THEN
                RETURN 'DROP FUNCTION ' || UPPER(p_object_name) || ';';
            WHEN 'PACKAGE' THEN
                RETURN 'DROP PACKAGE ' || UPPER(p_object_name) || ';';
            WHEN 'INDEX' THEN
                RETURN 'DROP INDEX ' || UPPER(p_object_name) || ';';
            ELSE
                RETURN '-- Неизвестный тип объекта: ' || p_object_type;
        END CASE;
    END;

    -- Получение текста индекса
    FUNCTION get_index_ddl(p_schema VARCHAR2, p_index_name VARCHAR2) RETURN CLOB IS
        v_ddl CLOB;
    BEGIN
        FOR rec IN (
            SELECT i.index_name, i.index_type, i.table_name,
                   LISTAGG(c.column_name || 
                           CASE WHEN c.descend = 'DESC' THEN ' DESC' END, ', ')
                   WITHIN GROUP (ORDER BY c.column_position) cols,
                   i.uniqueness
            FROM all_indexes i
            JOIN all_ind_columns c ON i.index_name = c.index_name
                                    AND i.owner = c.index_owner
            WHERE i.owner = UPPER(p_schema)
              AND i.index_name = UPPER(p_index_name)
            GROUP BY i.index_name, i.index_type, i.table_name, i.uniqueness
        ) LOOP
            v_ddl := 'CREATE ';
            IF rec.uniqueness = 'UNIQUE' THEN
                v_ddl := v_ddl || 'UNIQUE ';
            END IF;
            v_ddl := v_ddl || 'INDEX ' || UPPER(p_index_name) || 
                     ' ON ' || rec.table_name || 
                     ' (' || rec.cols || ');';
        END LOOP;
        
        RETURN v_ddl;
    END;

    -- Проверка существования объекта
    FUNCTION object_exists(p_schema VARCHAR2, p_object_name VARCHAR2,
                            p_object_type VARCHAR2) RETURN BOOLEAN IS
        v_count NUMBER;
    BEGIN
        SELECT COUNT(*) INTO v_count
        FROM all_objects
        WHERE owner = UPPER(p_schema)
          AND object_name = UPPER(p_object_name)
          AND object_type = UPPER(p_object_type);
        
        RETURN v_count > 0;
    END;

    -- Сравнение объектов одного типа
    FUNCTION compare_objects_by_type(p_dev_schema VARCHAR2, p_prod_schema VARCHAR2,
                                      p_object_type VARCHAR2) RETURN t_object_list IS
        v_result t_object_list;
        v_idx NUMBER := 0;
        v_dev_objects sys.odcivarchar2list := sys.odcivarchar2list();
        v_prod_objects sys.odcivarchar2list := sys.odcivarchar2list();
    BEGIN
        CASE UPPER(p_object_type)
            WHEN 'PROCEDURE' THEN
                v_dev_objects := get_procedures(p_dev_schema);
                v_prod_objects := get_procedures(p_prod_schema);
            WHEN 'FUNCTION' THEN
                v_dev_objects := get_functions(p_dev_schema);
                v_prod_objects := get_functions(p_prod_schema);
            WHEN 'PACKAGE' THEN
                v_dev_objects := get_packages(p_dev_schema);
                v_prod_objects := get_packages(p_prod_schema);
            WHEN 'INDEX' THEN
                v_dev_objects := get_indexes(p_dev_schema);
                v_prod_objects := get_indexes(p_prod_schema);
        END CASE;
        
        -- Объекты есть в DEV, но нет в PROD
        FOR i IN 1..v_dev_objects.COUNT LOOP
            IF NOT object_exists(p_prod_schema, v_dev_objects(i), p_object_type) THEN
                v_idx := v_idx + 1;
                v_result(v_idx).object_name := v_dev_objects(i);
                v_result(v_idx).object_type := p_object_type;
                v_result(v_idx).difference_type := 'MISSING_IN_PROD';
                v_result(v_idx).ddl_script := generate_object_ddl(p_dev_schema, v_dev_objects(i), p_object_type);
            ELSE
                -- Проверяем, отличается ли исходный код
                DECLARE
                    v_dev_code CLOB;
                    v_prod_code CLOB;
                BEGIN
                    v_dev_code := get_source_code(p_dev_schema, v_dev_objects(i), p_object_type);
                    v_prod_code := get_source_code(p_prod_schema, v_dev_objects(i), p_object_type);
                    
                    IF v_dev_code != v_prod_code THEN
                        v_idx := v_idx + 1;
                        v_result(v_idx).object_name := v_dev_objects(i);
                        v_result(v_idx).object_type := p_object_type;
                        v_result(v_idx).difference_type := 'CODE_DIFF';
                        v_result(v_idx).ddl_script := generate_object_ddl(p_dev_schema, v_dev_objects(i), p_object_type);
                        v_result(v_idx).source_dev := v_dev_code;
                        v_result(v_idx).source_prod := v_prod_code;
                    END IF;
                END;
            END IF;
        END LOOP;
        
        -- Объекты есть в PROD, но нет в DEV (для генерации скрипта удаления)
        FOR i IN 1..v_prod_objects.COUNT LOOP
            IF NOT object_exists(p_dev_schema, v_prod_objects(i), p_object_type) THEN
                v_idx := v_idx + 1;
                v_result(v_idx).object_name := v_prod_objects(i);
                v_result(v_idx).object_type := p_object_type;
                v_result(v_idx).difference_type := 'MISSING_IN_DEV';
                v_result(v_idx).ddl_script := generate_object_drop_ddl(v_prod_objects(i), p_object_type);
            END IF;
        END LOOP;
        
        RETURN v_result;
    END;

    -- Основная процедура сравнения всех объектов
    PROCEDURE compare_all_objects(
        p_dev_schema IN VARCHAR2,
        p_prod_schema IN VARCHAR2
    ) IS
        v_result t_object_list;
        v_table_diff schema_compare.t_table_list;
    BEGIN
        DBMS_OUTPUT.PUT_LINE('========================================');
        DBMS_OUTPUT.PUT_LINE('Полное сравнение схем');
        DBMS_OUTPUT.PUT_LINE(p_dev_schema || ' vs ' || p_prod_schema);
        DBMS_OUTPUT.PUT_LINE('========================================');
        
        -- Сравнение таблиц
        DBMS_OUTPUT.PUT_LINE('');
        DBMS_OUTPUT.PUT_LINE('=== ТАБЛИЦЫ ===');
        v_table_diff := schema_compare.get_table_diff(p_dev_schema, p_prod_schema);
        IF v_table_diff.COUNT = 0 THEN
            DBMS_OUTPUT.PUT_LINE('Таблицы идентичны!');
        ELSE
            FOR i IN 1..v_table_diff.COUNT LOOP
                DBMS_OUTPUT.PUT_LINE('----------------------------------------');
                DBMS_OUTPUT.PUT_LINE('Объект: ' || v_table_diff(i).table_name || 
                                     ' (' || v_table_diff(i).table_type || ')');
                DBMS_OUTPUT.PUT_LINE('Тип отличия: ' || v_table_diff(i).difference_type);
                DBMS_OUTPUT.PUT_LINE('DDL:');
                DBMS_OUTPUT.PUT_LINE(v_table_diff(i).ddl_script);
            END LOOP;
        END IF;
        
        -- Сравнение процедур
        DBMS_OUTPUT.PUT_LINE('');
        DBMS_OUTPUT.PUT_LINE('=== ПРОЦЕДУРЫ ===');
        v_result := compare_objects_by_type(p_dev_schema, p_prod_schema, 'PROCEDURE');
        IF v_result.COUNT = 0 THEN
            DBMS_OUTPUT.PUT_LINE('Процедуры идентичны!');
        ELSE
            FOR i IN 1..v_result.COUNT LOOP
                DBMS_OUTPUT.PUT_LINE('----------------------------------------');
                DBMS_OUTPUT.PUT_LINE('Объект: ' || v_result(i).object_name);
                DBMS_OUTPUT.PUT_LINE('Тип отличия: ' || v_result(i).difference_type);
                DBMS_OUTPUT.PUT_LINE('DDL:');
                DBMS_OUTPUT.PUT_LINE(v_result(i).ddl_script);
            END LOOP;
        END IF;
        
        -- Сравнение функций
        DBMS_OUTPUT.PUT_LINE('');
        DBMS_OUTPUT.PUT_LINE('=== ФУНКЦИИ ===');
        v_result := compare_objects_by_type(p_dev_schema, p_prod_schema, 'FUNCTION');
        IF v_result.COUNT = 0 THEN
            DBMS_OUTPUT.PUT_LINE('Функции идентичны!');
        ELSE
            FOR i IN 1..v_result.COUNT LOOP
                DBMS_OUTPUT.PUT_LINE('----------------------------------------');
                DBMS_OUTPUT.PUT_LINE('Объект: ' || v_result(i).object_name);
                DBMS_OUTPUT.PUT_LINE('Тип отличия: ' || v_result(i).difference_type);
                DBMS_OUTPUT.PUT_LINE('DDL:');
                DBMS_OUTPUT.PUT_LINE(v_result(i).ddl_script);
            END LOOP;
        END IF;
        
        -- Сравнение пакетов
        DBMS_OUTPUT.PUT_LINE('');
        DBMS_OUTPUT.PUT_LINE('=== ПАКЕТЫ ===');
        v_result := compare_objects_by_type(p_dev_schema, p_prod_schema, 'PACKAGE');
        IF v_result.COUNT = 0 THEN
            DBMS_OUTPUT.PUT_LINE('Пакеты идентичны!');
        ELSE
            FOR i IN 1..v_result.COUNT LOOP
                DBMS_OUTPUT.PUT_LINE('----------------------------------------');
                DBMS_OUTPUT.PUT_LINE('Объект: ' || v_result(i).object_name);
                DBMS_OUTPUT.PUT_LINE('Тип отличия: ' || v_result(i).difference_type);
                DBMS_OUTPUT.PUT_LINE('DDL:');
                DBMS_OUTPUT.PUT_LINE(v_result(i).ddl_script);
            END LOOP;
        END IF;
        
        -- Сравнение индексов
        DBMS_OUTPUT.PUT_LINE('');
        DBMS_OUTPUT.PUT_LINE('=== ИНДЕКСЫ ===');
        v_result := compare_objects_by_type(p_dev_schema, p_prod_schema, 'INDEX');
        IF v_result.COUNT = 0 THEN
            DBMS_OUTPUT.PUT_LINE('Индексы идентичны!');
        ELSE
            FOR i IN 1..v_result.COUNT LOOP
                DBMS_OUTPUT.PUT_LINE('----------------------------------------');
                DBMS_OUTPUT.PUT_LINE('Объект: ' || v_result(i).object_name);
                DBMS_OUTPUT.PUT_LINE('Тип отличия: ' || v_result(i).difference_type);
                DBMS_OUTPUT.PUT_LINE('DDL:');
                DBMS_OUTPUT.PUT_LINE(v_result(i).ddl_script);
            END LOOP;
        END IF;
        
        DBMS_OUTPUT.PUT_LINE('========================================');
    END;

END schema_compare_v2;
/

-- Тестирование
-- SET SERVEROUTPUT ON SIZE UNLIMITED
-- EXEC schema_compare_v2.compare_all_objects('DEV', 'PROD');
