CREATE OR REPLACE PACKAGE schema_compare_pkg AS
    PROCEDURE compare_schemas(
        p_dev_schema IN VARCHAR2,
        p_prod_schema IN VARCHAR2,
        p_output OUT VARCHAR2
    );
    PROCEDURE compare_objects(
        p_dev_schema IN VARCHAR2,
        p_prod_schema IN VARCHAR2,
        p_object_type IN VARCHAR2,
        p_output OUT VARCHAR2
    );
    PROCEDURE generate_migration_script(
        p_dev_schema IN VARCHAR2,
        p_prod_schema IN VARCHAR2,
        p_output OUT CLOB
    );
    FUNCTION detect_cycles(p_schema VARCHAR2) RETURN VARCHAR2;
END schema_compare_pkg;
/
CREATE OR REPLACE PACKAGE BODY schema_compare_pkg AS

    FUNCTION get_table_order(p_schema VARCHAR2) 
    RETURN SYS_REFCURSOR IS
        v_cursor SYS_REFCURSOR;
    BEGIN
        OPEN v_cursor FOR
            WITH fk_deps AS (
                SELECT 
                    c.table_name,
                    ref.table_name as parent_table,
                    LEVEL as lvl
                FROM all_constraints c
                JOIN all_constraints ref 
                    ON c.r_owner = ref.owner 
                    AND c.r_constraint_name = ref.constraint_name
                WHERE c.owner = p_schema 
                    AND c.constraint_type = 'R'
                    AND ref.owner = p_schema
                START WITH c.table_name NOT IN (
                    SELECT DISTINCT table_name 
                    FROM all_constraints 
                    WHERE owner = p_schema AND constraint_type = 'R'
                )
                CONNECT BY NOCYCLE PRIOR c.table_name = ref.table_name
            )
            SELECT DISTINCT t.table_name
            FROM all_tables t
            WHERE t.owner = p_schema
            ORDER BY 
                CASE WHEN t.table_name NOT IN (SELECT table_name FROM fk_deps) THEN 0 
                     ELSE NVL((SELECT MAX(lvl) FROM fk_deps fd WHERE fd.table_name = t.table_name), 999)
                END;
        RETURN v_cursor;
    END;

    FUNCTION detect_cycles(p_schema VARCHAR2) RETURN VARCHAR2 IS
        v_result CLOB := '';
        v_cycle_count NUMBER := 0;
        v_table1 VARCHAR2(128);
        v_table2 VARCHAR2(128);
    BEGIN
        FOR rec IN (
            SELECT 
                c.constraint_name,
                c.table_name,
                (SELECT ref.table_name FROM all_constraints ref 
                 WHERE ref.owner = c.r_owner AND ref.constraint_name = c.r_constraint_name) as ref_table
            FROM all_constraints c
            WHERE c.owner = p_schema AND c.constraint_type = 'R'
        ) LOOP
            IF rec.table_name = rec.ref_table THEN
                v_result := v_result || 'Self-referencing FK: ' || rec.table_name || 
                           ' -> ' || rec.ref_table || ' via ' || rec.constraint_name || CHR(10);
                v_cycle_count := v_cycle_count + 1;
            ELSIF rec.ref_table IS NOT NULL THEN
                BEGIN
                    SELECT (SELECT ref.table_name FROM all_constraints ref 
                           WHERE ref.owner = c2.r_owner AND ref.constraint_name = c2.r_constraint_name)
                    INTO v_table2
                    FROM all_constraints c2
                    WHERE c2.owner = p_schema 
                        AND c2.constraint_type = 'R'
                        AND c2.table_name = rec.ref_table
                        AND c2.r_owner = p_schema
                        AND EXISTS (
                            SELECT 1 FROM all_constraints ref3
                            WHERE ref3.owner = c2.r_owner
                                AND ref3.constraint_name = c2.r_constraint_name
                                AND ref3.table_name = rec.table_name
                        );
                    
                    IF v_table2 = rec.table_name THEN
                        v_result := v_result || 'Circular reference: ' || rec.table_name || 
                                   ' -> ' || rec.ref_table || ' -> ' || v_table2 || CHR(10);
                        v_cycle_count := v_cycle_count + 1;
                    END IF;
                EXCEPTION
                    WHEN NO_DATA_FOUND THEN NULL;
                END;
            END IF;
        END LOOP;
        
        IF v_cycle_count = 0 THEN
            v_result := 'No cycles detected';
        END IF;
        
        RETURN v_result;
    END;

    FUNCTION compare_plsql_object(
        p_dev_schema VARCHAR2,
        p_prod_schema VARCHAR2,
        p_object_name VARCHAR2,
        p_object_type VARCHAR2
    ) RETURN BOOLEAN IS
        v_dev_source CLOB;
        v_prod_source CLOB;
    BEGIN
        BEGIN
            SELECT LISTAGG(s.text, '') WITHIN GROUP (ORDER BY s.line)
            INTO v_dev_source
            FROM all_source s
            WHERE s.owner = p_dev_schema 
                AND s.name = p_object_name
                AND s.type = p_object_type;
        EXCEPTION
            WHEN NO_DATA_FOUND THEN
                v_dev_source := NULL;
        END;
        
        BEGIN
            SELECT LISTAGG(s.text, '') WITHIN GROUP (ORDER BY s.line)
            INTO v_prod_source
            FROM all_source s
            WHERE s.owner = p_prod_schema 
                AND s.name = p_object_name
                AND s.type = p_object_type;
        EXCEPTION
            WHEN NO_DATA_FOUND THEN
                v_prod_source := NULL;
        END;
        
        IF v_dev_source IS NULL AND v_prod_source IS NULL THEN
            RETURN TRUE;
        ELSIF v_dev_source IS NULL OR v_prod_source IS NULL THEN
            RETURN FALSE;
        END IF;
        
        RETURN REPLACE(v_dev_source, ' ', '') = REPLACE(v_prod_source, ' ', '');
    END;

    FUNCTION compare_index(
        p_dev_schema VARCHAR2,
        p_prod_schema VARCHAR2,
        p_index_name VARCHAR2
    ) RETURN BOOLEAN IS
        v_dev_uniqueness VARCHAR2(10);
        v_prod_uniqueness VARCHAR2(10);
        v_dev_columns VARCHAR2(4000);
        v_prod_columns VARCHAR2(4000);
        v_dev_table VARCHAR2(128);
        v_prod_table VARCHAR2(128);
    BEGIN
        BEGIN
            SELECT i.table_name, i.uniqueness,
                   LISTAGG(ic.column_name, ',') WITHIN GROUP (ORDER BY ic.column_position)
            INTO v_dev_table, v_dev_uniqueness, v_dev_columns
            FROM all_indexes i
            JOIN all_ind_columns ic ON i.index_name = ic.index_name AND i.owner = ic.index_owner
            WHERE i.owner = p_dev_schema AND i.index_name = p_index_name
            GROUP BY i.table_name, i.uniqueness;
        EXCEPTION
            WHEN NO_DATA_FOUND THEN
                RETURN FALSE;
        END;
        
        BEGIN
            SELECT i.table_name, i.uniqueness,
                   LISTAGG(ic.column_name, ',') WITHIN GROUP (ORDER BY ic.column_position)
            INTO v_prod_table, v_prod_uniqueness, v_prod_columns
            FROM all_indexes i
            JOIN all_ind_columns ic ON i.index_name = ic.index_name AND i.owner = ic.index_owner
            WHERE i.owner = p_prod_schema AND i.index_name = p_index_name
            GROUP BY i.table_name, i.uniqueness;
        EXCEPTION
            WHEN NO_DATA_FOUND THEN
                RETURN FALSE;
        END;
        
        RETURN v_dev_uniqueness = v_prod_uniqueness 
            AND v_dev_columns = v_prod_columns
            AND v_dev_table = v_prod_table;
    END;

    FUNCTION compare_columns(
        p_dev_schema VARCHAR2, 
        p_prod_schema VARCHAR2, 
        p_table_name VARCHAR2
    ) RETURN NUMBER IS
        v_dev_count NUMBER;
        v_prod_count NUMBER;
        v_match_count NUMBER;
    BEGIN
        SELECT COUNT(*) INTO v_dev_count
        FROM all_tab_columns
        WHERE owner = p_dev_schema AND table_name = p_table_name;
        
        SELECT COUNT(*) INTO v_prod_count
        FROM all_tab_columns
        WHERE owner = p_prod_schema AND table_name = p_table_name;
        
        IF v_dev_count != v_prod_count THEN
            RETURN 1;
        END IF;
        
        SELECT COUNT(*) INTO v_match_count
        FROM (
            SELECT column_name, data_type, data_length, data_precision, data_scale, nullable
            FROM all_tab_columns
            WHERE owner = p_dev_schema AND table_name = p_table_name
            MINUS
            SELECT column_name, data_type, data_length, data_precision, data_scale, nullable
            FROM all_tab_columns
            WHERE owner = p_prod_schema AND table_name = p_table_name
        );
        
        IF v_match_count > 0 THEN
            RETURN 1;
        END IF;
        
        RETURN 0;
    EXCEPTION
        WHEN OTHERS THEN 
            RETURN 1;
    END;

    FUNCTION get_table_ddl(
        p_owner VARCHAR2, 
        p_table_name VARCHAR2
    ) RETURN VARCHAR2 IS
        v_col_ddl VARCHAR2(2000);
        v_result VARCHAR2(4000);
    BEGIN
        v_col_ddl := '';
        FOR rec IN (
            SELECT column_name, data_type, data_length, data_precision, data_scale, nullable, data_default
            FROM all_tab_columns
            WHERE owner = p_owner AND table_name = p_table_name
            ORDER BY column_id
        ) LOOP
            IF LENGTH(v_col_ddl) > 0 THEN
                v_col_ddl := v_col_ddl || ', ';
            END IF;
            
            v_col_ddl := v_col_ddl || rec.column_name || ' ' || rec.data_type;
            IF rec.data_type IN ('VARCHAR2', 'CHAR') THEN
                v_col_ddl := v_col_ddl || '(' || rec.data_length || ')';
            ELSIF rec.data_type IN ('NUMBER') AND rec.data_precision IS NOT NULL THEN
                v_col_ddl := v_col_ddl || '(' || rec.data_precision || ',' || NVL(rec.data_scale, 0) || ')';
            END IF;
            IF rec.nullable = 'N' THEN
                v_col_ddl := v_col_ddl || ' NOT NULL';
            END IF;
            IF rec.data_default IS NOT NULL THEN
                v_col_ddl := v_col_ddl || ' DEFAULT ' || RTRIM(rec.data_default);
            END IF;
        END LOOP;
        
        v_result := 'CREATE TABLE ' || p_table_name || ' (' || v_col_ddl || ')';
        RETURN v_result;
    END;

    FUNCTION get_index_ddl(
        p_owner VARCHAR2, 
        p_index_name VARCHAR2
    ) RETURN VARCHAR2 IS
        v_ddl VARCHAR2(4000);
        v_table_name VARCHAR2(128);
        v_cols VARCHAR2(1000);
        v_uniqueness VARCHAR2(10);
    BEGIN
        SELECT table_name, uniqueness INTO v_table_name, v_uniqueness
        FROM all_indexes
        WHERE owner = p_owner AND index_name = p_index_name;
        
        SELECT LISTAGG(column_name, ', ') WITHIN GROUP (ORDER BY column_position)
        INTO v_cols
        FROM all_ind_columns
        WHERE index_owner = p_owner AND index_name = p_index_name;
        
        v_ddl := 'CREATE';
        IF v_uniqueness = 'UNIQUE' THEN
            v_ddl := v_ddl || ' UNIQUE';
        END IF;
        v_ddl := v_ddl || ' INDEX ' || p_index_name || ' ON ' || v_table_name || ' (' || v_cols || ')';
        RETURN v_ddl;
    EXCEPTION
        WHEN OTHERS THEN RETURN NULL;
    END;

    FUNCTION generate_alter_table(
        p_dev_schema VARCHAR2,
        p_prod_schema VARCHAR2,
        p_table_name VARCHAR2
    ) RETURN CLOB IS
        v_alter CLOB := '';
        v_first BOOLEAN := TRUE;
    BEGIN
        FOR rec IN (
            SELECT column_name, data_type, data_length, data_precision, data_scale, nullable
            FROM all_tab_columns
            WHERE owner = p_dev_schema AND table_name = p_table_name
            MINUS
            SELECT column_name, data_type, data_length, data_precision, data_scale, nullable
            FROM all_tab_columns
            WHERE owner = p_prod_schema AND table_name = p_table_name
        ) LOOP
            IF v_first THEN
                v_alter := v_alter || 'ALTER TABLE ' || p_table_name || ' ADD (';
                v_first := FALSE;
            ELSE
                v_alter := v_alter || ', ';
            END IF;
            
            v_alter := v_alter || rec.column_name || ' ' || rec.data_type;
            IF rec.data_type IN ('VARCHAR2', 'CHAR') THEN
                v_alter := v_alter || '(' || rec.data_length || ')';
            END IF;
            IF rec.data_type IN ('NUMBER') AND rec.data_precision IS NOT NULL THEN
                v_alter := v_alter || '(' || rec.data_precision || ',' || NVL(rec.data_scale, 0) || ')';
            END IF;
            IF rec.nullable = 'N' THEN
                v_alter := v_alter || ' NOT NULL';
            END IF;
        END LOOP;
        
        IF NOT v_first THEN
            v_alter := v_alter || ');' || CHR(10);
        END IF;
        
        FOR rec IN (
            SELECT dev.column_name, dev.data_type, dev.data_length, 
                   dev.data_precision, dev.data_scale, dev.nullable
            FROM all_tab_columns dev
            JOIN all_tab_columns prod 
                ON dev.column_name = prod.column_name
                AND dev.table_name = prod.table_name
            WHERE dev.owner = p_dev_schema 
                AND prod.owner = p_prod_schema
                AND dev.table_name = p_table_name
                AND prod.table_name = p_table_name
                AND (dev.data_type != prod.data_type OR
                     dev.data_length != prod.data_length OR
                     NVL(dev.data_precision, -1) != NVL(prod.data_precision, -1) OR
                     NVL(dev.data_scale, -1) != NVL(prod.data_scale, -1) OR
                     dev.nullable != prod.nullable)
        ) LOOP
            v_alter := v_alter || 'ALTER TABLE ' || p_table_name || 
                      ' MODIFY (' || rec.column_name || ' ' || rec.data_type;
            IF rec.data_type IN ('VARCHAR2', 'CHAR') THEN
                v_alter := v_alter || '(' || rec.data_length || ')';
            END IF;
            IF rec.data_type IN ('NUMBER') AND rec.data_precision IS NOT NULL THEN
                v_alter := v_alter || '(' || rec.data_precision || ',' || NVL(rec.data_scale, 0) || ')';
            END IF;
            IF rec.nullable = 'N' THEN
                v_alter := v_alter || ' NOT NULL';
            END IF;
            v_alter := v_alter || ');' || CHR(10);
        END LOOP;
        
        RETURN v_alter;
    END;

    PROCEDURE compare_schemas(
        p_dev_schema IN VARCHAR2,
        p_prod_schema IN VARCHAR2,
        p_output OUT VARCHAR2
    ) IS
        v_result CLOB;
        v_missing_in_prod CLOB;
        v_diff_tables CLOB;
        v_cycle_msg VARCHAR2(4000);
    BEGIN
        v_result := '=== TABLES COMPARISON ===' || CHR(10);
        
        v_result := v_result || CHR(10) || '=== CYCLE DETECTION ===' || CHR(10);
        v_cycle_msg := detect_cycles(p_dev_schema);
        v_result := v_result || v_cycle_msg || CHR(10);
        
        FOR rec IN (
            SELECT table_name
            FROM all_tables
            WHERE owner = p_dev_schema
            MINUS
            SELECT table_name
            FROM all_tables
            WHERE owner = p_prod_schema
            ORDER BY table_name
        ) LOOP
            v_missing_in_prod := v_missing_in_prod || rec.table_name || CHR(10);
        END LOOP;
        
        IF v_missing_in_prod IS NOT NULL THEN
            v_result := v_result || 'Tables missing in Prod:' || CHR(10) || v_missing_in_prod;
        END IF;
        
        FOR rec IN (
            SELECT table_name
            FROM all_tables
            WHERE owner = p_dev_schema
            INTERSECT
            SELECT table_name
            FROM all_tables
            WHERE owner = p_prod_schema
        ) LOOP
            IF compare_columns(p_dev_schema, p_prod_schema, rec.table_name) = 1 THEN
                v_diff_tables := v_diff_tables || rec.table_name || CHR(10);
            END IF;
        END LOOP;
        
        IF v_diff_tables IS NOT NULL THEN
            v_result := v_result || 'Tables with different structure:' || CHR(10) || v_diff_tables;
        END IF;
        
        p_output := v_result;
    END;

    PROCEDURE compare_objects(
        p_dev_schema IN VARCHAR2,
        p_prod_schema IN VARCHAR2,
        p_object_type IN VARCHAR2,
        p_output OUT VARCHAR2
    ) IS
        v_result CLOB;
        v_missing_in_prod CLOB;
        v_missing_in_dev CLOB;
        v_diff_tables CLOB;
    BEGIN
        v_result := '=== ' || p_object_type || ' COMPARISON ===' || CHR(10);
        
        FOR rec IN (
            SELECT object_name
            FROM all_objects
            WHERE owner = p_dev_schema AND object_type = p_object_type
            MINUS
            SELECT object_name
            FROM all_objects
            WHERE owner = p_prod_schema AND object_type = p_object_type
            ORDER BY object_name
        ) LOOP
            v_missing_in_prod := v_missing_in_prod || rec.object_name || CHR(10);
        END LOOP;
        
        IF v_missing_in_prod IS NOT NULL THEN
            v_result := v_result || 'Missing in Prod:' || CHR(10) || v_missing_in_prod || CHR(10);
        END IF;
        
        FOR rec IN (
            SELECT object_name
            FROM all_objects
            WHERE owner = p_prod_schema AND object_type = p_object_type
            MINUS
            SELECT object_name
            FROM all_objects
            WHERE owner = p_dev_schema AND object_type = p_object_type
            ORDER BY object_name
        ) LOOP
            v_missing_in_dev := v_missing_in_dev || rec.object_name || CHR(10);
        END LOOP;
        
        IF v_missing_in_dev IS NOT NULL THEN
            v_result := v_result || 'Extra in Prod:' || CHR(10) || v_missing_in_dev || CHR(10);
        END IF;
        
        IF p_object_type = 'TABLE' THEN
            FOR rec IN (
                SELECT table_name
                FROM all_tables
                WHERE owner = p_dev_schema
                INTERSECT
                SELECT table_name
                FROM all_tables
                WHERE owner = p_prod_schema
            ) LOOP
                IF compare_columns(p_dev_schema, p_prod_schema, rec.table_name) = 1 THEN
                    v_diff_tables := v_diff_tables || rec.table_name || CHR(10);
                END IF;
            END LOOP;
            
            IF v_diff_tables IS NOT NULL THEN
                v_result := v_result || 'Tables with different structure:' || CHR(10) || v_diff_tables;
            END IF;
        END IF;
        
        p_output := v_result;
    END;

    PROCEDURE generate_migration_script(
        p_dev_schema IN VARCHAR2,
        p_prod_schema IN VARCHAR2,
        p_output OUT CLOB
    ) IS
        v_script CLOB := '';
        v_cursor SYS_REFCURSOR;
        v_table_name VARCHAR2(128);
        v_alter CLOB;
        v_ddl VARCHAR2(4000);
        v_exists NUMBER;
    BEGIN
        v_script := '-- Migration script from ' || p_dev_schema || ' to ' || p_prod_schema || CHR(10);
        
        v_script := v_script || CHR(10) || '-- Dropping extra objects' || CHR(10);
        
        FOR drop_rec IN (
            SELECT object_name
            FROM all_objects
            WHERE owner = p_prod_schema AND object_type = 'INDEX'
            MINUS
            SELECT object_name
            FROM all_objects
            WHERE owner = p_dev_schema AND object_type = 'INDEX'
        ) LOOP
            v_script := v_script || 'DROP INDEX ' || p_prod_schema || '.' || drop_rec.object_name || ';' || CHR(10);
        END LOOP;
        
        FOR drop_rec IN (
            SELECT object_name, object_type
            FROM all_objects
            WHERE owner = p_prod_schema 
                AND object_type IN ('PROCEDURE', 'FUNCTION', 'PACKAGE', 'VIEW')
            MINUS
            SELECT object_name, object_type
            FROM all_objects
            WHERE owner = p_dev_schema 
                AND object_type IN ('PROCEDURE', 'FUNCTION', 'PACKAGE', 'VIEW')
        ) LOOP
            v_script := v_script || 'DROP ' || drop_rec.object_type || ' ' || p_prod_schema || '.' || drop_rec.object_name || ';' || CHR(10);
        END LOOP;
        
        FOR drop_rec IN (
            SELECT table_name
            FROM all_tables
            WHERE owner = p_prod_schema
            MINUS
            SELECT table_name
            FROM all_tables
            WHERE owner = p_dev_schema
        ) LOOP
            v_script := v_script || 'DROP TABLE ' || p_prod_schema || '.' || drop_rec.table_name || ' CASCADE CONSTRAINTS;' || CHR(10);
        END LOOP;
        
        v_script := v_script || CHR(10) || '-- Modifying existing tables' || CHR(10);
        
        FOR rec IN (
            SELECT table_name
            FROM all_tables
            WHERE owner = p_dev_schema
            INTERSECT
            SELECT table_name
            FROM all_tables
            WHERE owner = p_prod_schema
        ) LOOP
            IF compare_columns(p_dev_schema, p_prod_schema, rec.table_name) = 1 THEN
                v_alter := generate_alter_table(p_dev_schema, p_prod_schema, rec.table_name);
                v_script := v_script || v_alter;
            END IF;
        END LOOP;
        
        v_script := v_script || CHR(10) || '-- Creating new tables' || CHR(10);
        
        FOR tbl_rec IN (
            SELECT table_name
            FROM all_tables
            WHERE owner = p_dev_schema
            ORDER BY table_name
        ) LOOP
            SELECT COUNT(*) INTO v_exists
            FROM all_tables
            WHERE owner = p_prod_schema AND table_name = tbl_rec.table_name;
            
            IF v_exists = 0 THEN
                v_ddl := get_table_ddl(p_dev_schema, tbl_rec.table_name);
                v_script := v_script || v_ddl || ';' || CHR(10);
            END IF;
        END LOOP;
        
        v_script := v_script || CHR(10) || '-- Creating indexes' || CHR(10);
        
        FOR idx_rec IN (
            SELECT index_name
            FROM all_indexes
            WHERE owner = p_dev_schema
            AND index_name NOT IN (
                SELECT constraint_name FROM all_constraints WHERE owner = p_dev_schema
            )
            MINUS
            SELECT index_name
            FROM all_indexes
            WHERE owner = p_prod_schema
        ) LOOP
            v_ddl := get_index_ddl(p_dev_schema, idx_rec.index_name);
            IF v_ddl IS NOT NULL THEN
                v_script := v_script || v_ddl || ';' || CHR(10);
            END IF;
        END LOOP;
        
        p_output := v_script;
    END;
END schema_compare_pkg;
/