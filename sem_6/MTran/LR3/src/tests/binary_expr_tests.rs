// Тесты для правила binary-expr = expr binop expr
// binop = Mul / Gt

/// N * N → BinOp { op: "*", left: Id("N"), right: Id("N") }
#[test]
fn test_binary_expr_mul_ids() {
    let mut lexer = Lexer::new("N * N".to_string());
    let tokens = lexer.tokenize();
    let mut parser = Parser::new(tokens);
    let nodes = parser.parse_all();
    assert!(!nodes.is_empty());
    match &nodes[0] {
        ASTNode::BinOp { op, left, right } => {
            assert_eq!(op, "*");
            match left.as_ref() {
                ASTNode::Id(name) => assert_eq!(name, "N"),
                _ => panic!("ожидался Id слева"),
            }
            match right.as_ref() {
                ASTNode::Id(name) => assert_eq!(name, "N"),
                _ => panic!("ожидался Id справа"),
            }
        }
        _ => panic!("ожидался BinOp"),
    }
}

/// 2 * 3 → BinOp { op: "*", left: Const("2"), right: Const("3") }
#[test]
fn test_binary_expr_mul_consts() {
    let mut lexer = Lexer::new("2 * 3".to_string());
    let tokens = lexer.tokenize();
    let mut parser = Parser::new(tokens);
    let nodes = parser.parse_all();
    assert!(!nodes.is_empty());
    match &nodes[0] {
        ASTNode::BinOp { op, left, right } => {
            assert_eq!(op, "*");
            match left.as_ref() {
                ASTNode::Const(v) => assert_eq!(v, "2"),
                _ => panic!("ожидался Const слева"),
            }
            match right.as_ref() {
                ASTNode::Const(v) => assert_eq!(v, "3"),
                _ => panic!("ожидался Const справа"),
            }
        }
        _ => panic!("ожидался BinOp"),
    }
}

/// A > B → Condition { op: ">", left: Id("A"), right: Id("B") }
#[test]
fn test_binary_expr_gt_ids() {
    let mut lexer = Lexer::new("A > B".to_string());
    let tokens = lexer.tokenize();
    let mut parser = Parser::new(tokens);
    let nodes = parser.parse_all();
    assert!(!nodes.is_empty());
    match &nodes[0] {
        ASTNode::Condition { op, left, right } => {
            assert_eq!(op, ">");
            match left.as_ref() {
                ASTNode::Id(name) => assert_eq!(name, "A"),
                _ => panic!("ожидался Id слева"),
            }
            match right.as_ref() {
                ASTNode::Id(name) => assert_eq!(name, "B"),
                _ => panic!("ожидался Id справа"),
            }
        }
        _ => panic!("ожидался Condition"),
    }
}

/// 5 > 3 → Condition { op: ">", left: Const("5"), right: Const("3") }
#[test]
fn test_binary_expr_gt_consts() {
    let mut lexer = Lexer::new("5 > 3".to_string());
    let tokens = lexer.tokenize();
    let mut parser = Parser::new(tokens);
    let nodes = parser.parse_all();
    assert!(!nodes.is_empty());
    match &nodes[0] {
        ASTNode::Condition { op, left, right } => {
            assert_eq!(op, ">");
            match left.as_ref() {
                ASTNode::Const(v) => assert_eq!(v, "5"),
                _ => panic!("ожидался Const слева"),
            }
            match right.as_ref() {
                ASTNode::Const(v) => assert_eq!(v, "3"),
                _ => panic!("ожидался Const справа"),
            }
        }
        _ => panic!("ожидался Condition"),
    }
}

/// X * 2 → BinOp { op: "*", left: Id("X"), right: Const("2") }
#[test]
fn test_binary_expr_mul_mixed() {
    let mut lexer = Lexer::new("X * 2".to_string());
    let tokens = lexer.tokenize();
    let mut parser = Parser::new(tokens);
    let nodes = parser.parse_all();
    assert!(!nodes.is_empty());
    match &nodes[0] {
        ASTNode::BinOp { op, left, right } => {
            assert_eq!(op, "*");
            match left.as_ref() {
                ASTNode::Id(name) => assert_eq!(name, "X"),
                _ => panic!("ожидался Id слева"),
            }
            match right.as_ref() {
                ASTNode::Const(v) => assert_eq!(v, "2"),
                _ => panic!("ожидался Const справа"),
            }
        }
        _ => panic!("ожидался BinOp"),
    }
}

/// Count > 0 → Condition { op: ">", left: Id("Count"), right: Const("0") }
#[test]
fn test_binary_expr_gt_mixed() {
    let mut lexer = Lexer::new("Count > 0".to_string());
    let tokens = lexer.tokenize();
    let mut parser = Parser::new(tokens);
    let nodes = parser.parse_all();
    assert!(!nodes.is_empty());
    match &nodes[0] {
        ASTNode::Condition { op, left, right } => {
            assert_eq!(op, ">");
            match left.as_ref() {
                ASTNode::Id(name) => assert_eq!(name, "Count"),
                _ => panic!("ожидался Id слева"),
            }
            match right.as_ref() {
                ASTNode::Const(v) => assert_eq!(v, "0"),
                _ => panic!("ожидался Const справа"),
            }
        }
        _ => panic!("ожидался Condition"),
    }
}

/// Result = A * B → Assignment { id: "Result", expr: BinOp { op: "*" } }
#[test]
fn test_binary_expr_in_assignment() {
    let mut lexer = Lexer::new("Result = A * B".to_string());
    let tokens = lexer.tokenize();
    let mut parser = Parser::new(tokens);
    let nodes = parser.parse_all();
    assert!(!nodes.is_empty());
    match &nodes[0] {
        ASTNode::Assignment { id, expr } => {
            assert_eq!(id, "Result");
            match expr.as_ref() {
                ASTNode::BinOp { op, left, right } => {
                    assert_eq!(op, "*");
                    match left.as_ref() {
                        ASTNode::Id(name) => assert_eq!(name, "A"),
                        _ => panic!("ожидался Id слева"),
                    }
                    match right.as_ref() {
                        ASTNode::Id(name) => assert_eq!(name, "B"),
                        _ => panic!("ожидался Id справа"),
                    }
                }
                _ => panic!("ожидался BinOp"),
            }
        }
        _ => panic!("ожидался Assignment"),
    }
}

/// foo() -> N * N. → FunctionDef { body: [BinOp { op: "*" }] }
#[test]
fn test_binary_expr_in_function_body() {
    let mut lexer = Lexer::new("foo() -> N * N.".to_string());
    let tokens = lexer.tokenize();
    let mut parser = Parser::new(tokens);
    let nodes = parser.parse_all();
    assert!(!nodes.is_empty());
    match &nodes[0] {
        ASTNode::FunctionDef { name, args, body } => {
            assert_eq!(name, "foo");
            assert!(args.is_empty());
            assert_eq!(body.len(), 1);
            match &body[0] {
                ASTNode::BinOp { op, left, right } => {
                    assert_eq!(op, "*");
                    match left.as_ref() {
                        ASTNode::Id(name) => assert_eq!(name, "N"),
                        _ => panic!("ожидался Id слева"),
                    }
                    match right.as_ref() {
                        ASTNode::Id(name) => assert_eq!(name, "N"),
                        _ => panic!("ожидался Id справа"),
                    }
                }
                _ => panic!("ожидался BinOp в теле функции"),
            }
        }
        _ => panic!("ожидался FunctionDef"),
    }
}

/// [1 * 2, 3 > 4] → List с BinOp и Condition внутри
#[test]
fn test_binary_expr_in_list() {
    let mut lexer = Lexer::new("[1 * 2, 3 > 4]".to_string());
    let tokens = lexer.tokenize();
    let mut parser = Parser::new(tokens);
    let nodes = parser.parse_all();
    assert!(!nodes.is_empty());
    match &nodes[0] {
        ASTNode::List(items) => {
            assert_eq!(items.len(), 2);
            match &items[0] {
                ASTNode::BinOp { op, .. } => assert_eq!(op, "*"),
                _ => panic!("ожидался BinOp на позиции 0"),
            }
            match &items[1] {
                ASTNode::Condition { op, .. } => assert_eq!(op, ">"),
                _ => panic!("ожидался Condition на позиции 1"),
            }
        }
        _ => panic!("ожидался List"),
    }
}

/// case ?PI > 3 of true -> ok end → Case с Condition в guard
#[test]
fn test_binary_expr_case_guard() {
    let mut lexer = Lexer::new("case ?PI > 3 of true -> ok end".to_string());
    let tokens = lexer.tokenize();
    let mut parser = Parser::new(tokens);
    let nodes = parser.parse_all();
    assert!(!nodes.is_empty());
    match &nodes[0] {
        ASTNode::Case { expr, clauses } => {
            assert_eq!(clauses.len(), 1);
            match expr.as_ref() {
                ASTNode::Condition { op, left, right } => {
                    assert_eq!(op, ">");
                    match left.as_ref() {
                        ASTNode::MacroVar(name) => assert_eq!(name, "PI"),
                        _ => panic!("ожидался MacroVar слева"),
                    }
                    match right.as_ref() {
                        ASTNode::Const(v) => assert_eq!(v, "3"),
                        _ => panic!("ожидался Const справа"),
                    }
                }
                _ => panic!("ожидался Condition в guard"),
            }
        }
        _ => panic!("ожидался Case"),
    }
}

/// 3.14 * 2.0 → BinOp { op: "*" } с float-константами
#[test]
fn test_binary_expr_mul_float() {
    let mut lexer = Lexer::new("3.14 * 2.0".to_string());
    let tokens = lexer.tokenize();
    let mut parser = Parser::new(tokens);
    let nodes = parser.parse_all();
    assert!(!nodes.is_empty());
    match &nodes[0] {
        ASTNode::BinOp { op, .. } => assert_eq!(op, "*"),
        _ => panic!("ожидался BinOp"),
    }
}

/// A * B > C → Condition (>) с вложенным BinOp (*) слева (приоритет: * > сравнение)
#[test]
fn test_binary_expr_precedence() {
    let mut lexer = Lexer::new("A * B > C".to_string());
    let tokens = lexer.tokenize();
    let mut parser = Parser::new(tokens);
    let nodes = parser.parse_all();
    assert!(!nodes.is_empty());
    match &nodes[0] {
        ASTNode::Condition { op, left, right } => {
            assert_eq!(op, ">");
            match left.as_ref() {
                ASTNode::BinOp { op: mul_op, .. } => {
                    assert_eq!(mul_op, "*", "BinOp должен быть левым ребёнком Condition");
                }
                _ => panic!("ожидался BinOp слева от >"),
            }
            match right.as_ref() {
                ASTNode::Id(name) => assert_eq!(name, "C"),
                _ => panic!("ожидался Id справа"),
            }
        }
        _ => panic!("ожидался Condition (корневой узел — сравнение)"),
    }
}

/// * 5 → ошибка: парсер должен зафиксировать синтаксическую ошибку
#[test]
fn test_binary_expr_missing_lhs() {
    let mut lexer = Lexer::new("* 5".to_string());
    let tokens = lexer.tokenize();
    let mut parser = Parser::new(tokens);
    let nodes = parser.parse_all();
    assert!(!nodes.is_empty(), "парсер должен вернуть хотя бы один узел");
    assert!(parser.errors.len() > 0, "парсер должен зафиксировать ошибку при отсутствии левого операнда");
}
