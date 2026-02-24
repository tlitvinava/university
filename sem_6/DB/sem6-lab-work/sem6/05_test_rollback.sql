SELECT * FROM LR2.GROUPS ORDER BY ID;


SELECT * FROM LR2.STUDENTS ORDER BY ID;

-- Откат к состоянию после вставки студентов
-- все студенты в своих группах
DECLARE
    v_target_timestamp TIMESTAMP := TIMESTAMP '2026-02-19 15:00:00';
BEGIN
    LR2.restore_database_to_timestamp(v_target_timestamp);
END;
/

SELECT * FROM LR2.STUDENTS ORDER BY ID;
SELECT * FROM LR2.GROUPS ORDER BY ID;

-- Откат к состоянию после перевода студента (до удаления группы)
DECLARE
    v_target_timestamp TIMESTAMP := TIMESTAMP '2026-02-19 14:58:00';
BEGIN
    LR2.restore_database_to_timestamp(v_target_timestamp);
END;
/

SELECT * FROM LR2.STUDENTS ORDER BY ID;
SELECT * FROM LR2.GROUPS ORDER BY ID;

-- Откат к финальному состоянию (после удаления группы (студент без группы))
DECLARE
    v_target_timestamp TIMESTAMP := TIMESTAMP '2026-02-19 15:02:00';
BEGIN
    LR2.restore_database_to_timestamp(v_target_timestamp);
END;
/

SELECT * FROM LR2.STUDENTS ORDER BY ID;
SELECT * FROM LR2.GROUPS ORDER BY ID;

-- Восстановление на момент до удаления группы
DECLARE
    v_target_timestamp TIMESTAMP := TIMESTAMP '2026-02-15 15:00:07';
BEGIN
    LR2.restore_database_to_timestamp(v_target_timestamp);
END;
/

-- Полное восстановление БД
-- Все группы на месте, все студенты в правильных группах
SELECT * FROM LR2.GROUPS ORDER BY ID;
SELECT * FROM LR2.STUDENTS ORDER BY ID;


-- Финальное состояние после удаления группы
DECLARE
    v_target_timestamp TIMESTAMP := TIMESTAMP '2026-02-15 15:00:10';
BEGIN
    LR2.restore_database_to_timestamp(v_target_timestamp);
END;
/

SELECT * FROM LR2.GROUPS ORDER BY ID;
SELECT * FROM LR2.STUDENTS ORDER BY ID;


-- журнал с группами
SELECT 
    LOG_ID,
    ACTION_TYPE,
    GROUP_ID,
    OLD_NAME,
    NEW_NAME,
    OLD_C_VAL,
    NEW_C_VAL,
    TO_CHAR(ACTION_TIMESTAMP, 'YYYY-MM-DD HH24:MI:SS.FF') AS ACTION_TIME
FROM LR2.GROUPS_LOG 
ORDER BY ACTION_TIMESTAMP;

-- журнал со студентами
SELECT 
    LOG_ID,
    ACTION_TYPE,
    STUDENT_ID,
    OLD_NAME,
    NEW_NAME,
    OLD_GROUP_ID,
    NEW_GROUP_ID,
    TO_CHAR(ACTION_TIMESTAMP, 'YYYY-MM-DD HH24:MI:SS.FF') AS ACTION_TIME
FROM LR2.STUDENTS_LOG 
ORDER BY ACTION_TIMESTAMP;

-- удаленные группы и их студенты
SELECT 
    gsl.LOG_ID,
    gsl.GROUP_LOG_ID,
    gsl.STUDENT_ID,
    gsl.GROUP_ID,
    g.NAME AS DELETED_GROUP_NAME,
    TO_CHAR(gsl.ACTION_TIMESTAMP, 'YYYY-MM-DD HH24:MI:SS.FF') AS ACTION_TIME
FROM LR2.GROUPS_STUDENTS_LOG gsl
JOIN LR2.GROUPS_LOG gl ON gsl.GROUP_LOG_ID = gl.LOG_ID
LEFT JOIN LR2.GROUPS g ON gsl.GROUP_ID = g.ID
ORDER BY gsl.ACTION_TIMESTAMP;
