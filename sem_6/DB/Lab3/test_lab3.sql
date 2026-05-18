DECLARE
    v_output VARCHAR2(4000);
    v_clob   CLOB;
    v_result CLOB;

    PROCEDURE safe_exec(p_sql VARCHAR2) IS
    BEGIN
        EXECUTE IMMEDIATE p_sql;
    EXCEPTION 
        WHEN OTHERS THEN 
            NULL;
    END;

    PROCEDURE print_table_details(p_schema VARCHAR2, p_table VARCHAR2) IS
    BEGIN
        DBMS_OUTPUT.PUT_LINE('=== ' || p_schema || '.' || p_table || ' ===');

        DBMS_OUTPUT.PUT_LINE('Columns:');
        FOR c IN (
            SELECT column_name, data_type,
                   data_length AS len,
                   data_precision AS prec,
                   data_scale AS scale,
                   nullable,
                   data_default
            FROM all_tab_columns
            WHERE owner = p_schema AND table_name = p_table
            ORDER BY column_id
        ) LOOP
            DBMS_OUTPUT.PUT_LINE(
                '  ' || c.column_name || ' ' ||
                c.data_type ||
                CASE WHEN c.data_type IN ('VARCHAR2','CHAR') THEN '('||c.len||')'
                     WHEN c.data_type='NUMBER' AND c.prec IS NOT NULL THEN '('||c.prec||','||NVL(c.scale,0)||')'
                     ELSE ''
                END ||
                ' ' || CASE WHEN c.nullable='N' THEN 'NOT NULL' ELSE 'NULL' END ||
                CASE WHEN c.data_default IS NOT NULL THEN ' DEFAULT ' || c.data_default ELSE '' END
            );
        END LOOP;

        DBMS_OUTPUT.PUT_LINE('Constraints:');
        FOR k IN (
            SELECT constraint_name, constraint_type
            FROM all_constraints
            WHERE owner = p_schema AND table_name = p_table
            ORDER BY constraint_type
        ) LOOP
            DBMS_OUTPUT.PUT_LINE('  ' || k.constraint_name || ' (' || k.constraint_type || ')');
        END LOOP;

        DBMS_OUTPUT.PUT_LINE('Indexes:');
        FOR i IN (
            SELECT index_name, uniqueness
            FROM all_indexes
            WHERE owner = p_schema AND table_name = p_table
        ) LOOP
            DBMS_OUTPUT.PUT_LINE('  ' || i.index_name || ' ' || i.uniqueness);
        END LOOP;

        DBMS_OUTPUT.PUT_LINE('');
    END;

    PROCEDURE print_object_details(p_schema VARCHAR2, p_object_type VARCHAR2) IS
    BEGIN
        DBMS_OUTPUT.PUT_LINE('=== ' || p_schema || ' ' || p_object_type || ' ===');
        FOR obj IN (
            SELECT object_name, object_type, status
            FROM all_objects
            WHERE owner = p_schema AND object_type = p_object_type
            ORDER BY object_name
        ) LOOP
            DBMS_OUTPUT.PUT_LINE('  ' || obj.object_name || ' (' || obj.status || ')');
        END LOOP;
        DBMS_OUTPUT.PUT_LINE('');
    END;

BEGIN
    safe_exec('DROP USER C##DEV CASCADE');
    safe_exec('DROP USER C##PROD CASCADE');
    
    safe_exec('CREATE USER C##DEV IDENTIFIED BY dev');
    safe_exec('CREATE USER C##PROD IDENTIFIED BY prod');
    safe_exec('GRANT CONNECT, RESOURCE TO C##DEV');
    safe_exec('GRANT CONNECT, RESOURCE TO C##PROD');
    safe_exec('GRANT CREATE VIEW, CREATE PROCEDURE, CREATE SEQUENCE TO C##DEV');
    safe_exec('GRANT CREATE VIEW, CREATE PROCEDURE, CREATE SEQUENCE TO C##PROD');
    safe_exec('GRANT SELECT ANY DICTIONARY TO C##DEV');
    safe_exec('GRANT SELECT ANY DICTIONARY TO C##PROD');
    
    safe_exec('
        CREATE TABLE C##DEV.DEV_TEST_PARENT (
            ID NUMBER,
            NAME VARCHAR2(100) NOT NULL,
            CREATE_DATE DATE DEFAULT SYSDATE,
            STATUS VARCHAR2(20) DEFAULT ''ACTIVE'',
            CONSTRAINT DEV_PARENT_PK PRIMARY KEY (ID)
        )');

    safe_exec('
        CREATE TABLE C##DEV.DEV_TEST_CHILD (
            ID NUMBER,
            PARENT_ID NUMBER,
            DESCRIPTION VARCHAR2(200),
            VALUE NUMBER(10,2) DEFAULT 0,
            CREATED_BY VARCHAR2(30),
            CONSTRAINT DEV_CHILD_PK PRIMARY KEY (ID),
            CONSTRAINT DEV_CHILD_FK FOREIGN KEY (PARENT_ID)
                REFERENCES C##DEV.DEV_TEST_PARENT(ID)
        )');

    safe_exec('
        CREATE TABLE C##DEV.DEV_ONLY_TABLE (
            ID NUMBER,
            CODE VARCHAR2(50) NOT NULL,
            AMOUNT NUMBER(12,2),
            CONSTRAINT DEV_ONLY_PK PRIMARY KEY (ID)
        )');

    safe_exec('CREATE INDEX C##DEV.DEV_CHILD_IDX ON C##DEV.DEV_TEST_CHILD(PARENT_ID)');
    safe_exec('CREATE UNIQUE INDEX C##DEV.DEV_PARENT_NAME_IDX ON C##DEV.DEV_TEST_PARENT(NAME)');

    safe_exec('
        CREATE OR REPLACE PROCEDURE C##DEV.DEV_TEST_PROC AS
        BEGIN
            DBMS_OUTPUT.PUT_LINE(''Hello from DEV'');
        END;');

    safe_exec('
        CREATE OR REPLACE FUNCTION C##DEV.DEV_TEST_FUNC RETURN NUMBER AS
        BEGIN
            RETURN 100;
        END;');

    safe_exec('
        CREATE OR REPLACE PACKAGE C##DEV.DEV_TEST_PKG AS
            FUNCTION get_value RETURN NUMBER;
            PROCEDURE set_value(p_val NUMBER);
        END;');

    safe_exec('
        CREATE OR REPLACE PACKAGE BODY C##DEV.DEV_TEST_PKG AS
            v_global NUMBER := 0;
            FUNCTION get_value RETURN NUMBER AS
            BEGIN
                RETURN v_global;
            END;
            PROCEDURE set_value(p_val NUMBER) AS
            BEGIN
                v_global := p_val;
            END;
        END;');

    safe_exec('CREATE SEQUENCE C##DEV.DEV_TEST_SEQ START WITH 1');

    safe_exec('
        CREATE OR REPLACE VIEW C##DEV.DEV_TEST_VIEW AS
        SELECT p.ID, p.NAME, c.DESCRIPTION
        FROM C##DEV.DEV_TEST_PARENT p
        LEFT JOIN C##DEV.DEV_TEST_CHILD c ON p.ID = c.PARENT_ID');
    
    safe_exec('
        CREATE TABLE C##PROD.PROD_TEST_PARENT (
            ID NUMBER,
            NAME VARCHAR2(100) NOT NULL,
            CREATE_DATE DATE DEFAULT SYSDATE,
            CONSTRAINT PROD_PARENT_PK PRIMARY KEY (ID)
        )');

    safe_exec('
        CREATE TABLE C##PROD.PROD_TEST_CHILD (
            ID NUMBER,
            PARENT_ID NUMBER,
            DESCRIPTION VARCHAR2(250),
            VALUE NUMBER(8,2),
            CONSTRAINT PROD_CHILD_PK PRIMARY KEY (ID),
            CONSTRAINT PROD_CHILD_FK FOREIGN KEY (PARENT_ID)
                REFERENCES C##PROD.PROD_TEST_PARENT(ID)
        )');

    safe_exec('CREATE INDEX C##PROD.PROD_CHILD_IDX ON C##PROD.PROD_TEST_CHILD(PARENT_ID, DESCRIPTION)');

    safe_exec('
        CREATE OR REPLACE PROCEDURE C##PROD.DEV_TEST_PROC AS
        BEGIN
            DBMS_OUTPUT.PUT_LINE(''Hello from PROD - modified'');
            DBMS_OUTPUT.PUT_LINE(''Extra line'');
        END;');

    safe_exec('
        CREATE OR REPLACE FUNCTION C##PROD.DEV_TEST_FUNC RETURN NUMBER AS
        BEGIN
            RETURN 100;
        END;');

    safe_exec('
        CREATE OR REPLACE PACKAGE C##PROD.DEV_TEST_PKG AS
            FUNCTION get_value RETURN NUMBER;
            FUNCTION get_extra RETURN NUMBER;
        END;');

    safe_exec('
        CREATE TABLE C##PROD.PROD_EXTRA_TABLE (
            ID NUMBER PRIMARY KEY,
            DATA VARCHAR2(100)
        )');

    DBMS_OUTPUT.PUT_LINE('=== DEV STRUCTURE ===');
    print_table_details('C##DEV', 'DEV_TEST_PARENT');
    print_table_details('C##DEV', 'DEV_TEST_CHILD');
    print_table_details('C##DEV', 'DEV_ONLY_TABLE');

    DBMS_OUTPUT.PUT_LINE('=== PROD STRUCTURE ===');
    print_table_details('C##PROD', 'PROD_TEST_PARENT');
    print_table_details('C##PROD', 'PROD_TEST_CHILD');
    print_table_details('C##PROD', 'PROD_EXTRA_TABLE');

    DBMS_OUTPUT.PUT_LINE('=== TEST 1: compare_objects for TABLES ===');
    BEGIN
        schema_compare_pkg.compare_objects('C##DEV', 'C##PROD', 'TABLE', v_output);
        DBMS_OUTPUT.PUT_LINE(v_output);
    EXCEPTION WHEN OTHERS THEN
        DBMS_OUTPUT.PUT_LINE('ERROR: ' || SQLERRM);
    END;
    DBMS_OUTPUT.PUT_LINE('');
    
    print_object_details('C##DEV', 'PROCEDURE');
    print_object_details('C##DEV', 'FUNCTION');
    print_object_details('C##DEV', 'PACKAGE');
    print_object_details('C##DEV', 'VIEW');
    print_object_details('C##DEV', 'SEQUENCE');
    
    print_object_details('C##PROD', 'PROCEDURE');
    print_object_details('C##PROD', 'FUNCTION');
    print_object_details('C##PROD', 'PACKAGE');

    DBMS_OUTPUT.PUT_LINE('=== TEST 2: compare_objects for PROCEDURES ===');
    BEGIN
        schema_compare_pkg.compare_objects('C##DEV', 'C##PROD', 'PROCEDURE', v_output);
        DBMS_OUTPUT.PUT_LINE(v_output);
    EXCEPTION WHEN OTHERS THEN
        DBMS_OUTPUT.PUT_LINE('ERROR: ' || SQLERRM);
    END;
    DBMS_OUTPUT.PUT_LINE('');

    DBMS_OUTPUT.PUT_LINE('=== TEST 3: compare_objects for FUNCTIONS ===');
    BEGIN
        schema_compare_pkg.compare_objects('C##DEV', 'C##PROD', 'FUNCTION', v_output);
        DBMS_OUTPUT.PUT_LINE(v_output);
    EXCEPTION WHEN OTHERS THEN
        DBMS_OUTPUT.PUT_LINE('ERROR: ' || SQLERRM);
    END;
    DBMS_OUTPUT.PUT_LINE('');

    DBMS_OUTPUT.PUT_LINE('=== TEST 4: compare_objects for PACKAGES ===');
    BEGIN
        schema_compare_pkg.compare_objects('C##DEV', 'C##PROD', 'PACKAGE', v_output);
        DBMS_OUTPUT.PUT_LINE(v_output);
    EXCEPTION WHEN OTHERS THEN
        DBMS_OUTPUT.PUT_LINE('ERROR: ' || SQLERRM);
    END;
    DBMS_OUTPUT.PUT_LINE('');

    DBMS_OUTPUT.PUT_LINE('=== TEST 5: compare_objects for INDEXES ===');
    BEGIN
        schema_compare_pkg.compare_objects('C##DEV', 'C##PROD', 'INDEX', v_output);
        DBMS_OUTPUT.PUT_LINE(v_output);
    EXCEPTION WHEN OTHERS THEN
        DBMS_OUTPUT.PUT_LINE('ERROR: ' || SQLERRM);
    END;
    DBMS_OUTPUT.PUT_LINE('');

    DBMS_OUTPUT.PUT_LINE('=== TEST 6: generate_migration_script ===');
    BEGIN
        schema_compare_pkg.generate_migration_script('C##DEV', 'C##PROD', v_clob);
        DBMS_OUTPUT.PUT_LINE('Script length: ' || DBMS_LOB.GETLENGTH(v_clob));
        DBMS_OUTPUT.PUT_LINE('First 2000 characters:');
        DBMS_OUTPUT.PUT_LINE(DBMS_LOB.SUBSTR(v_clob, 2000, 1));
    EXCEPTION WHEN OTHERS THEN
        DBMS_OUTPUT.PUT_LINE('ERROR: ' || SQLERRM);
    END;
    DBMS_OUTPUT.PUT_LINE('');

    DBMS_OUTPUT.PUT_LINE('=== TEST 7: detect_cycles - Circular References ===');
    DBMS_OUTPUT.PUT_LINE('Adding: DEPARTMENT and EMPLOYEE tables with circular FK references');
    BEGIN
        safe_exec('CREATE TABLE C##DEV.DEPARTMENT (dept_id NUMBER PRIMARY KEY, name VARCHAR2(100))');
        safe_exec('CREATE TABLE C##DEV.EMPLOYEE (emp_id NUMBER PRIMARY KEY, dept_id NUMBER, name VARCHAR2(100))');
        safe_exec('ALTER TABLE C##DEV.EMPLOYEE ADD CONSTRAINT emp_dept_fk FOREIGN KEY (dept_id) REFERENCES C##DEV.DEPARTMENT(dept_id)');
        
        DBMS_OUTPUT.PUT_LINE('Foreign keys before cycle:');
        FOR fk IN (
            SELECT c.constraint_name, c.table_name, ref.table_name AS ref_table
            FROM all_constraints c
            JOIN all_constraints ref ON c.r_owner = ref.owner AND c.r_constraint_name = ref.constraint_name
            WHERE c.owner = 'C##DEV' AND c.constraint_type = 'R'
        ) LOOP
            DBMS_OUTPUT.PUT_LINE('  ' || fk.constraint_name || ': ' || fk.table_name || ' -> ' || fk.ref_table);
        END LOOP;
        
        safe_exec('ALTER TABLE C##DEV.DEPARTMENT ADD CONSTRAINT dept_mgr_fk FOREIGN KEY (dept_id) REFERENCES C##DEV.EMPLOYEE(emp_id)');
        
        DBMS_OUTPUT.PUT_LINE('Foreign keys after adding circular reference:');
        FOR fk IN (
            SELECT c.constraint_name, c.table_name, ref.table_name AS ref_table
            FROM all_constraints c
            JOIN all_constraints ref ON c.r_owner = ref.owner AND c.r_constraint_name = ref.constraint_name
            WHERE c.owner = 'C##DEV' AND c.constraint_type = 'R'
        ) LOOP
            DBMS_OUTPUT.PUT_LINE('  ' || fk.constraint_name || ': ' || fk.table_name || ' -> ' || fk.ref_table);
        END LOOP;
        DBMS_OUTPUT.PUT_LINE('');
        
        v_output := schema_compare_pkg.detect_cycles('C##DEV');
        DBMS_OUTPUT.PUT_LINE('Cycle detection after adding circular references:');
        DBMS_OUTPUT.PUT_LINE(v_output);

        DBMS_OUTPUT.PUT_LINE('');
        DBMS_OUTPUT.PUT_LINE('--- REMOVING CYCLE: dropping dept_mgr_fk ---');
        safe_exec('ALTER TABLE C##DEV.DEPARTMENT DROP CONSTRAINT dept_mgr_fk');

        v_output := schema_compare_pkg.detect_cycles('C##DEV');
        DBMS_OUTPUT.PUT_LINE('Cycle detection after removing FK:');
        DBMS_OUTPUT.PUT_LINE(v_output);

        DBMS_OUTPUT.PUT_LINE('');
        DBMS_OUTPUT.PUT_LINE('--- RESTORING CYCLE: adding dept_mgr_fk again ---');
        safe_exec('ALTER TABLE C##DEV.DEPARTMENT ADD CONSTRAINT dept_mgr_fk FOREIGN KEY (dept_id) REFERENCES C##DEV.EMPLOYEE(emp_id)');

        v_output := schema_compare_pkg.detect_cycles('C##DEV');
        DBMS_OUTPUT.PUT_LINE('Cycle detection after restoring FK:');
        DBMS_OUTPUT.PUT_LINE(v_output);


        safe_exec('DROP TABLE C##DEV.EMPLOYEE CASCADE CONSTRAINTS');
        safe_exec('DROP TABLE C##DEV.DEPARTMENT CASCADE CONSTRAINTS');
    EXCEPTION WHEN OTHERS THEN
        DBMS_OUTPUT.PUT_LINE('ERROR: ' || SQLERRM);
        safe_exec('DROP TABLE C##DEV.EMPLOYEE CASCADE CONSTRAINTS');
        safe_exec('DROP TABLE C##DEV.DEPARTMENT CASCADE CONSTRAINTS');
    END;
    DBMS_OUTPUT.PUT_LINE('');

    DBMS_OUTPUT.PUT_LINE('=== TEST 8: compare_objects - Tables with different column types ===');
    BEGIN
        safe_exec('CREATE TABLE C##DEV.SAME_TABLE (id NUMBER, name VARCHAR2(100), amount NUMBER(10,2))');
        safe_exec('CREATE TABLE C##PROD.SAME_TABLE (id NUMBER, name CHAR(100), amount NUMBER(12,3))');
        
        DBMS_OUTPUT.PUT_LINE('C##DEV.SAME_TABLE columns:');
        FOR c IN (
            SELECT column_name, data_type, data_length, data_precision, data_scale
            FROM all_tab_columns
            WHERE owner = 'C##DEV' AND table_name = 'SAME_TABLE'
            ORDER BY column_id
        ) LOOP
            DBMS_OUTPUT.PUT_LINE('  ' || c.column_name || ' ' || c.data_type || 
                CASE WHEN c.data_type IN ('VARCHAR2','CHAR') THEN '('||c.data_length||')'
                     WHEN c.data_type='NUMBER' AND c.data_precision IS NOT NULL THEN '('||c.data_precision||','||NVL(c.data_scale,0)||')'
                     ELSE '' END);
        END LOOP;
        
        DBMS_OUTPUT.PUT_LINE('C##PROD.SAME_TABLE columns:');
        FOR c IN (
            SELECT column_name, data_type, data_length, data_precision, data_scale
            FROM all_tab_columns
            WHERE owner = 'C##PROD' AND table_name = 'SAME_TABLE'
            ORDER BY column_id
        ) LOOP
            DBMS_OUTPUT.PUT_LINE('  ' || c.column_name || ' ' || c.data_type || 
                CASE WHEN c.data_type IN ('VARCHAR2','CHAR') THEN '('||c.data_length||')'
                     WHEN c.data_type='NUMBER' AND c.data_precision IS NOT NULL THEN '('||c.data_precision||','||NVL(c.data_scale,0)||')'
                     ELSE '' END);
        END LOOP;
        
        DBMS_OUTPUT.PUT_LINE('');
        DBMS_OUTPUT.PUT_LINE('Comparison result:');
        schema_compare_pkg.compare_objects('C##DEV', 'C##PROD', 'TABLE', v_output);
        DBMS_OUTPUT.PUT_LINE(v_output);
        
        safe_exec('DROP TABLE C##DEV.SAME_TABLE');
        safe_exec('DROP TABLE C##PROD.SAME_TABLE');
    EXCEPTION WHEN OTHERS THEN
        DBMS_OUTPUT.PUT_LINE('ERROR: ' || SQLERRM);
        safe_exec('DROP TABLE C##DEV.SAME_TABLE');
        safe_exec('DROP TABLE C##PROD.SAME_TABLE');
    END;
    DBMS_OUTPUT.PUT_LINE('');

    DBMS_OUTPUT.PUT_LINE('=== ALL TESTS COMPLETED ===');

END;
/