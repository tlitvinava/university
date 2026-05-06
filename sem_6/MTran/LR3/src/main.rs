use std::collections::HashMap;
use std::env;
use std::fs;

// ==================== ЛЕКСЕР (из LR2) ====================

#[derive(Debug, Clone, PartialEq, Eq, Hash)]
enum TokenType {
    Id,
    Keyword,
    ConstInt,
    ConstFloat,
    ConstString,
    ConstBit,
    Assign,
    Plus,
    Mul,
    Minus,
    Div,
    Lt,
    Gt,
    Le,
    Ge,
    Arrow,
    Dot,
    Colon,
    Comma,
    Semicolon,
    Pipe,
    LParen,
    RParen,
    LBracket,
    RBracket,
    LBrace,
    RBrace,
    Exclamation,
    Question,
    Eof,
    Error(String),
}

#[derive(Debug, Clone)]
struct Token {
    token_type: TokenType,
    value: String,
    lexeme: String,
    line: usize,
    col: usize,
}

struct Lexer {
    input: Vec<char>,
    pos: usize,
    line: usize,
    col: usize,
    keywords: HashMap<String, usize>,
    keyword_list: Vec<String>,
    constants: Vec<(String, String)>,
    constant_map: HashMap<String, usize>,
    delimiters: HashMap<String, usize>,
    delimiter_list: Vec<String>,
    operators: HashMap<String, usize>,
    operator_list: Vec<String>,
    errors: Vec<String>,
}

impl Lexer {
    fn new(input: String) -> Self {
        Lexer {
            input: input.chars().collect(),
            pos: 0,
            line: 1,
            col: 1,
            keywords: HashMap::new(),
            keyword_list: Vec::new(),
            constants: Vec::new(),
            constant_map: HashMap::new(),
            delimiters: HashMap::new(),
            delimiter_list: Vec::new(),
            operators: HashMap::new(),
            operator_list: Vec::new(),
            errors: Vec::new(),
        }
    }

    fn peek(&self) -> Option<char> {
        self.input.get(self.pos).copied()
    }

    fn peek_next(&self) -> Option<char> {
        self.input.get(self.pos + 1).copied()
    }

    fn advance(&mut self) -> Option<char> {
        let ch = self.input.get(self.pos).copied();
        if let Some(c) = ch {
            self.pos += 1;
            if c == '\n' {
                self.line += 1;
                self.col = 1;
            } else {
                self.col += 1;
            }
        }
        ch
    }

    fn skip_whitespace(&mut self) {
        while let Some(c) = self.peek() {
            if c.is_whitespace() {
                self.advance();
            } else {
                break;
            }
        }
    }

    fn add_error(&mut self, message: String, line: usize, col: usize) {
        let error_msg = format!("ЛЕКСИЧЕСКАЯ ОШИБКА [{}:{}]: {}", line, col, message);
        self.errors.push(error_msg);
    }

    fn is_keyword(word: &str) -> bool {
        matches!(word,
            "module" | "export" | "import" | "define" | "record" | "when" | "if" | "case" | "of" | "end"
            | "fun" | "receive" | "after" | "try" | "catch" | "throw" | "begin" | "true" | "false"
            | "andalso" | "orelse" | "not" | "xor" | "and" | "or"
            | "bnot" | "band" | "bor" | "bxor" | "bsl" | "bsr"
        )
    }

    fn read_string(&mut self, line: usize, col: usize) -> Result<String, String> {
        let mut s = String::new();
        let mut escaped = false;

        while let Some(c) = self.peek() {
            if !escaped && c == '"' {
                self.advance();
                return Ok(s);
            } else if !escaped && c == '\\' {
                self.advance();
                escaped = true;
                continue;
            } else if !escaped && c == '\n' {
                return Err("Незакрытая строковая константа (новая строка внутри строки)".to_string());
            } else if escaped {
                match c {
                    'n' => s.push('\n'),
                    't' => s.push('\t'),
                    'r' => s.push('\r'),
                    '\\' => s.push('\\'),
                    '"' => s.push('"'),
                    _ => {
                        self.add_error(
                            format!("Неизвестная escape-последовательность: '\\{}'", c),
                            line,
                            col,
                        );
                        s.push(c);
                    }
                }
                escaped = false;
                self.advance();
            } else {
                s.push(c);
                self.advance();
            }
        }

        Err("Незакрытая строковая константа".to_string())
    }

    fn next_token(&mut self) -> Token {
        self.skip_whitespace();
        let line = self.line;
        let col = self.col;

        match self.peek() {
            None => Token {
                token_type: TokenType::Eof,
                value: "$".to_string(),
                lexeme: "$".to_string(),
                line,
                col,
            },
            Some('%') => {
                self.advance();
                while let Some(c) = self.peek() {
                    if c == '\n' {
                        break;
                    }
                    self.advance();
                }
                return self.next_token();
            }
            Some('=') => {
                self.advance();
                if self.peek() == Some('>') {
                    self.advance();
                    Token {
                        token_type: TokenType::Arrow,
                        value: "=>".to_string(),
                        lexeme: "=>".to_string(),
                        line,
                        col,
                    }
                } else {
                    Token {
                        token_type: TokenType::Assign,
                        value: "=".to_string(),
                        lexeme: "=".to_string(),
                        line,
                        col,
                    }
                }
            }
            Some('-') => {
                self.advance();
                if self.peek() == Some('>') {
                    self.advance();
                    Token {
                        token_type: TokenType::Arrow,
                        value: "->".to_string(),
                        lexeme: "->".to_string(),
                        line,
                        col,
                    }
                } else if self.peek() == Some('-') {
                    while let Some(c) = self.peek() {
                        if c == '\n' {
                            break;
                        }
                        self.advance();
                    }
                    return self.next_token();
                } else {
                    Token {
                        token_type: TokenType::Minus,
                        value: "-".to_string(),
                        lexeme: "-".to_string(),
                        line,
                        col,
                    }
                }
            }
            Some('<') => {
                self.advance();
                if self.peek() == Some('=') {
                    self.advance();
                    Token {
                        token_type: TokenType::Le,
                        value: "<=".to_string(),
                        lexeme: "<=".to_string(),
                        line,
                        col,
                    }
                } else if self.peek() == Some('-') {
                    self.advance();
                    Token {
                        token_type: TokenType::Arrow,
                        value: "<-".to_string(),
                        lexeme: "<-".to_string(),
                        line,
                        col,
                    }
                } else {
                    Token {
                        token_type: TokenType::Lt,
                        value: "<".to_string(),
                        lexeme: "<".to_string(),
                        line,
                        col,
                    }
                }
            }
            Some('>') => {
                self.advance();
                if self.peek() == Some('=') {
                    self.advance();
                    Token {
                        token_type: TokenType::Ge,
                        value: ">=".to_string(),
                        lexeme: ">=".to_string(),
                        line,
                        col,
                    }
                } else {
                    Token {
                        token_type: TokenType::Gt,
                        value: ">".to_string(),
                        lexeme: ">".to_string(),
                        line,
                        col,
                    }
                }
            }
            Some(':') => {
                self.advance();
                Token {
                    token_type: TokenType::Colon,
                    value: ":".to_string(),
                    lexeme: ":".to_string(),
                    line,
                    col,
                }
            }
            Some('.') => {
                self.advance();
                Token {
                    token_type: TokenType::Dot,
                    value: ".".to_string(),
                    lexeme: ".".to_string(),
                    line,
                    col,
                }
            }
            Some(',') => {
                self.advance();
                Token {
                    token_type: TokenType::Comma,
                    value: ",".to_string(),
                    lexeme: ",".to_string(),
                    line,
                    col,
                }
            }
            Some(';') => {
                self.advance();
                Token {
                    token_type: TokenType::Semicolon,
                    value: ";".to_string(),
                    lexeme: ";".to_string(),
                    line,
                    col,
                }
            }
            Some('|') => {
                self.advance();
                Token {
                    token_type: TokenType::Pipe,
                    value: "|".to_string(),
                    lexeme: "|".to_string(),
                    line,
                    col,
                }
            }
            Some('(') => {
                self.advance();
                Token {
                    token_type: TokenType::LParen,
                    value: "(".to_string(),
                    lexeme: "(".to_string(),
                    line,
                    col,
                }
            }
            Some(')') => {
                self.advance();
                Token {
                    token_type: TokenType::RParen,
                    value: ")".to_string(),
                    lexeme: ")".to_string(),
                    line,
                    col,
                }
            }
            Some('[') => {
                self.advance();
                Token {
                    token_type: TokenType::LBracket,
                    value: "[".to_string(),
                    lexeme: "[".to_string(),
                    line,
                    col,
                }
            }
            Some(']') => {
                self.advance();
                Token {
                    token_type: TokenType::RBracket,
                    value: "]".to_string(),
                    lexeme: "]".to_string(),
                    line,
                    col,
                }
            }
            Some('{') => {
                self.advance();
                Token {
                    token_type: TokenType::LBrace,
                    value: "{".to_string(),
                    lexeme: "{".to_string(),
                    line,
                    col,
                }
            }
            Some('}') => {
                self.advance();
                Token {
                    token_type: TokenType::RBrace,
                    value: "}".to_string(),
                    lexeme: "}".to_string(),
                    line,
                    col,
                }
            }
            Some('+') => {
                self.advance();
                Token {
                    token_type: TokenType::Plus,
                    value: "+".to_string(),
                    lexeme: "+".to_string(),
                    line,
                    col,
                }
            }
            Some('*') => {
                self.advance();
                Token {
                    token_type: TokenType::Mul,
                    value: "*".to_string(),
                    lexeme: "*".to_string(),
                    line,
                    col,
                }
            }
            Some('/') => {
                self.advance();
                if self.peek() == Some('/') {
                    while let Some(c) = self.peek() {
                        if c == '\n' {
                            break;
                        }
                        self.advance();
                    }
                    return self.next_token();
                } else {
                    Token {
                        token_type: TokenType::Div,
                        value: "/".to_string(),
                        lexeme: "/".to_string(),
                        line,
                        col,
                    }
                }
            }
            Some('!') => {
                self.advance();
                Token {
                    token_type: TokenType::Exclamation,
                    value: "!".to_string(),
                    lexeme: "!".to_string(),
                    line,
                    col,
                }
            }
            Some('?') => {
                self.advance();
                Token {
                    token_type: TokenType::Question,
                    value: "?".to_string(),
                    lexeme: "?".to_string(),
                    line,
                    col,
                }
            }
            Some(c) if c.is_ascii_digit() => {
                self.advance();
                let mut num = String::new();
                num.push(c);
                let start_line = line;
                let start_col = col;

                if c == '0' && self.peek() == Some('x') {
                    num.push(self.advance().unwrap());
                    let mut has_hex = false;
                    while let Some(ch) = self.peek() {
                        if ch.is_ascii_hexdigit()
                            || (ch >= 'a' && ch <= 'f')
                            || (ch >= 'A' && ch <= 'F')
                        {
                            num.push(ch);
                            has_hex = true;
                            self.advance();
                        } else {
                            break;
                        }
                    }
                    if !has_hex {
                        self.add_error(
                            "Шестнадцатеричное число не содержит цифр после 0x".to_string(),
                            start_line,
                            start_col,
                        );
                    }
                    let idx = self.add_constant(num.clone(), "INTEGER".to_string());
                    return Token {
                        token_type: TokenType::ConstInt,
                        value: format!("<CONST,{}>", idx),
                        lexeme: num,
                        line: start_line,
                        col: start_col,
                    };
                }

                let mut has_dot = false;
                let mut has_exp = false;
                while let Some(ch) = self.peek() {
                    if ch.is_ascii_digit() {
                        num.push(ch);
                        self.advance();
                    } else if ch == '.' && !has_dot && !has_exp {
                        num.push(ch);
                        has_dot = true;
                        self.advance();
                    } else if (ch == 'e' || ch == 'E') && !has_exp {
                        num.push(ch);
                        has_exp = true;
                        self.advance();
                        if let Some(sign) = self.peek() {
                            if sign == '+' || sign == '-' {
                                num.push(sign);
                                self.advance();
                            }
                        }
                    } else if ch == '#' {
                        self.advance();
                        break;
                    } else {
                        break;
                    }
                }

                if has_dot && num.ends_with('.') {
                    self.add_error(
                        "Число с плавающей точкой не может заканчиваться точкой".to_string(),
                        start_line,
                        start_col,
                    );
                }

                let tt = if has_dot || has_exp {
                    TokenType::ConstFloat
                } else {
                    TokenType::ConstInt
                };
                let info = if has_dot || has_exp {
                    "FLOAT"
                } else {
                    "INTEGER"
                };
                let idx = self.add_constant(num.clone(), info.to_string());
                Token {
                    token_type: tt,
                    value: format!("<CONST,{}>", idx),
                    lexeme: num,
                    line: start_line,
                    col: start_col,
                }
            }
            Some(c) if c.is_alphabetic() || c == '_' || c == '@' => {
                self.advance();
                let start_line = line;
                let start_col = col;
                let mut ident = String::new();
                ident.push(c);
                while let Some(ch) = self.peek() {
                    if ch.is_alphanumeric() || ch == '_' || ch == '@' {
                        ident.push(ch);
                        self.advance();
                    } else if ch == '/' && self.peek_next() == Some('0') {
                        ident.push(ch);
                        self.advance();
                        ident.push(self.advance().unwrap());
                        break;
                    } else {
                        break;
                    }
                }

                if Self::is_keyword(&ident) {
                    self.add_keyword(ident.clone());
                    Token {
                        token_type: TokenType::Keyword,
                        value: ident.clone(),
                        lexeme: ident,
                        line: start_line,
                        col: start_col,
                    }
                } else {
                    if ident.chars().next().map_or(false, |ch| ch.is_ascii_digit()) {
                        self.add_error(
                            format!("Идентификатор не может начинаться с цифры: '{}'", ident),
                            start_line,
                            start_col,
                        );
                    }
                    let idx = self.add_constant(ident.clone(), "ID".to_string());
                    Token {
                        token_type: TokenType::Id,
                        value: format!("<ID,{}>", idx),
                        lexeme: ident,
                        line: start_line,
                        col: start_col,
                    }
                }
            }
            Some(c) => {
                self.advance();
                self.add_error(
                    format!("Недопустимый символ: '{}' (код: {})", c, c as u32),
                    line,
                    col,
                );
                Token {
                    token_type: TokenType::Error(format!("unknown:{}", c)),
                    value: "ERROR".to_string(),
                    lexeme: c.to_string(),
                    line,
                    col,
                }
            }
        }
    }

    fn tokenize(&mut self) -> Vec<Token> {
        let mut tokens = Vec::new();
        loop {
            let t = self.next_token();
            let is_eof = t.token_type == TokenType::Eof;
            tokens.push(t);
            if is_eof {
                break;
            }
        }
        tokens
    }

    fn add_keyword(&mut self, keyword: String) {
        if !self.keywords.contains_key(&keyword) {
            let idx = self.keywords.len() + 1;
            self.keywords.insert(keyword.clone(), idx);
            self.keyword_list.push(keyword);
        }
    }

    fn add_constant(&mut self, name: String, const_type: String) -> usize {
        if let Some(&idx) = self.constant_map.get(&name) {
            return idx;
        }
        let idx = self.constants.len() + 1;
        self.constant_map.insert(name.clone(), idx);
        self.constants.push((name, const_type));
        idx
    }

    fn print_keywords(&self) {
        println!("\nТАБЛИЦА КЛЮЧЕВЫХ СЛОВ");
        println!("{:^6} {:<30}", "#", "Keyword");
        println!("{}", "-".repeat(38));
        for (i, kw) in self.keyword_list.iter().enumerate() {
            println!("{:^6} {:<30}", i + 1, kw);
        }
    }

    fn print_constants(&self) {
        println!("\nТАБЛИЦА КОНСТАНТ");
        println!("{:^6} {:<30} {:<12}", "#", "Constant", "Type");
        println!("{}", "-".repeat(52));
        for (i, (name, tp)) in self.constants.iter().enumerate() {
            println!("{:^6} {:<30} {:<12}", i + 1, name, tp);
        }
    }

    fn print_delimiters(&self) {
        println!("\nТАБЛИЦА РАЗДЕЛИТЕЛЕЙ");
        println!("{:^6} {:<20}", "#", "Delimiter");
        println!("{}", "-".repeat(28));
        for (i, delim) in self.delimiter_list.iter().enumerate() {
            println!("{:^6} {:<20}", i + 1, delim);
        }
    }

    fn print_operators(&self) {
        println!("\nТАБЛИЦА ОПЕРАТОРОВ");
        println!("{:^6} {:<20}", "#", "Operator");
        println!("{}", "-".repeat(28));
        for (i, op) in self.operator_list.iter().enumerate() {
            println!("{:^6} {:<20}", i + 1, op);
        }
    }

    fn print_errors(&self) {
        if self.errors.is_empty() {
            println!("\nЛЕКСИЧЕСКИХ ОШИБОК НЕ ОБНАРУЖЕНО");
        } else {
            println!("\nОБНАРУЖЕНЫ ЛЕКСИЧЕСКИЕ ОШИБКИ ({}):", self.errors.len());
            println!("{}", "=".repeat(60));
            for error in &self.errors {
                println!("{}", error);
            }
            println!("{}", "=".repeat(60));
        }
    }
}

// ==================== СИНТАКСИЧЕСКИЙ АНАЛИЗАТОР (LL(1) табличный метод) ====================

#[derive(Debug, Clone, PartialEq, Hash, Eq)]
enum NonTerminal {
    Program,
    ModuleDecl,
    ExportDecl,
    StmtList,
    Stmt,
    Expr,
    ExprTail,
    Term,
    TermTail,
    Factor,
    Atom,
    List,
    Map,
}

#[derive(Debug, Clone)]
enum ParseTreeNode {
    Terminal(Token),
    NonTerminal(NonTerminal, Vec<ParseTreeNode>),
}

type LL1Table = HashMap<(NonTerminal, TokenType), Vec<NonTerminal>>;

struct Parser {
    tokens: Vec<Token>,
    pos: usize,
    errors: Vec<String>,
}

impl Parser {
    fn new(tokens: Vec<Token>) -> Self {
        Parser {
            tokens,
            pos: 0,
            errors: Vec::new(),
        }
    }

    fn current_token(&self) -> &Token {
        self.tokens.get(self.pos).unwrap_or(self.tokens.last().unwrap())
    }

    fn consume(&mut self, expected: TokenType) -> Option<Token> {
        let token = self.current_token().clone();
        if std::mem::discriminant(&token.token_type) == std::mem::discriminant(&expected) {
            self.pos += 1;
            Some(token)
        } else {
            self.errors.push(format!(
                "СИНТАКСИЧЕСКАЯ ОШИБКА [{}:{}]: ожидался токен {:?}, найден {:?}",
                token.line, token.col, expected, token.token_type
            ));
            None
        }
    }

    fn build_ll1_table() -> LL1Table {
        let mut table: LL1Table = HashMap::new();

        // Program -> ModuleDecl ExportDecl StmtList
        table.insert(
            (NonTerminal::Program, TokenType::Keyword),
            vec![NonTerminal::ModuleDecl, NonTerminal::ExportDecl, NonTerminal::StmtList],
        );

        // ModuleDecl -> module ( Id ) .
        table.insert(
            (NonTerminal::ModuleDecl, TokenType::Keyword),
            vec![NonTerminal::ModuleDecl],
        );

        // ExportDecl -> export ( [ ... ] ) . | ε
        table.insert(
            (NonTerminal::ExportDecl, TokenType::Keyword),
            vec![NonTerminal::ExportDecl],
        );
        table.insert(
            (NonTerminal::ExportDecl, TokenType::Eof),
            vec![],  // ε
        );

        // StmtList -> Stmt StmtList | ε
        table.insert(
            (NonTerminal::StmtList, TokenType::Id),
            vec![NonTerminal::Stmt, NonTerminal::StmtList],
        );
        table.insert(
            (NonTerminal::StmtList, TokenType::Keyword),
            vec![NonTerminal::Stmt, NonTerminal::StmtList],
        );
        table.insert(
            (NonTerminal::StmtList, TokenType::Eof),
            vec![],  // ε
        );

        // Stmt -> Id = Expr . | Id ( ) Arrow ... | Keyword ...
        table.insert(
            (NonTerminal::Stmt, TokenType::Id),
            vec![NonTerminal::Stmt],
        );
        table.insert(
            (NonTerminal::Stmt, TokenType::Keyword),
            vec![NonTerminal::Stmt],
        );

        // Expr -> Term ExprTail
        table.insert(
            (NonTerminal::Expr, TokenType::Id),
            vec![NonTerminal::Term, NonTerminal::ExprTail],
        );
        table.insert(
            (NonTerminal::Expr, TokenType::ConstInt),
            vec![NonTerminal::Term, NonTerminal::ExprTail],
        );
        table.insert(
            (NonTerminal::Expr, TokenType::ConstFloat),
            vec![NonTerminal::Term, NonTerminal::ExprTail],
        );
        table.insert(
            (NonTerminal::Expr, TokenType::ConstString),
            vec![NonTerminal::Term, NonTerminal::ExprTail],
        );
        table.insert(
            (NonTerminal::Expr, TokenType::LParen),
            vec![NonTerminal::Term, NonTerminal::ExprTail],
        );

        // ExprTail -> (+|-) Term ExprTail | ε
        table.insert(
            (NonTerminal::ExprTail, TokenType::Plus),
            vec![NonTerminal::ExprTail],
        );
        table.insert(
            (NonTerminal::ExprTail, TokenType::Minus),
            vec![NonTerminal::ExprTail],
        );
        table.insert(
            (NonTerminal::ExprTail, TokenType::RParen),
            vec![],  // ε
        );
        table.insert(
            (NonTerminal::ExprTail, TokenType::Comma),
            vec![],  // ε
        );
        table.insert(
            (NonTerminal::ExprTail, TokenType::Dot),
            vec![],  // ε
        );
        table.insert(
            (NonTerminal::ExprTail, TokenType::RBracket),
            vec![],  // ε
        );
        table.insert(
            (NonTerminal::ExprTail, TokenType::RBrace),
            vec![],  // ε
        );

        // Term -> Factor TermTail
        table.insert(
            (NonTerminal::Term, TokenType::Id),
            vec![NonTerminal::Factor, NonTerminal::TermTail],
        );
        table.insert(
            (NonTerminal::Term, TokenType::ConstInt),
            vec![NonTerminal::Factor, NonTerminal::TermTail],
        );
        table.insert(
            (NonTerminal::Term, TokenType::ConstFloat),
            vec![NonTerminal::Factor, NonTerminal::TermTail],
        );
        table.insert(
            (NonTerminal::Term, TokenType::ConstString),
            vec![NonTerminal::Factor, NonTerminal::TermTail],
        );
        table.insert(
            (NonTerminal::Term, TokenType::LParen),
            vec![NonTerminal::Factor, NonTerminal::TermTail],
        );

        // TermTail -> (*|/) Factor TermTail | ε
        table.insert(
            (NonTerminal::TermTail, TokenType::Mul),
            vec![NonTerminal::TermTail],
        );
        table.insert(
            (NonTerminal::TermTail, TokenType::Div),
            vec![NonTerminal::TermTail],
        );
        table.insert(
            (NonTerminal::TermTail, TokenType::Plus),
            vec![],  // ε
        );
        table.insert(
            (NonTerminal::TermTail, TokenType::Minus),
            vec![],  // ε
        );
        table.insert(
            (NonTerminal::TermTail, TokenType::RParen),
            vec![],  // ε
        );

        // Factor -> Atom | ( Expr ) | List | Map
        table.insert(
            (NonTerminal::Factor, TokenType::Id),
            vec![NonTerminal::Atom],
        );
        table.insert(
            (NonTerminal::Factor, TokenType::ConstInt),
            vec![NonTerminal::Atom],
        );
        table.insert(
            (NonTerminal::Factor, TokenType::ConstFloat),
            vec![NonTerminal::Atom],
        );
        table.insert(
            (NonTerminal::Factor, TokenType::ConstString),
            vec![NonTerminal::Atom],
        );
        table.insert(
            (NonTerminal::Factor, TokenType::LParen),
            vec![NonTerminal::Factor],
        );
        table.insert(
            (NonTerminal::Factor, TokenType::LBracket),
            vec![NonTerminal::List],
        );
        table.insert(
            (NonTerminal::Factor, TokenType::LBrace),
            vec![NonTerminal::Map],
        );

        table
    }

    fn parse_with_table(&mut self, nt: NonTerminal, table: &LL1Table) -> ParseTreeNode {
        let token = self.current_token();
        let key = (nt.clone(), token.token_type.clone());

        if let Some(production) = table.get(&key) {
            if production.is_empty() {
                return ParseTreeNode::NonTerminal(nt, vec![]);
            }
            let mut children = Vec::new();
            for symbol in production {
                match symbol {
                    NonTerminal::Program => {
                        children.push(self.parse_with_table(NonTerminal::Program, table));
                    }
                    NonTerminal::ModuleDecl => {
                        children.push(self.parse_module_decl());
                    }
                    NonTerminal::ExportDecl => {
                        children.push(self.parse_export_decl());
                    }
                    NonTerminal::StmtList => {
                        children.push(self.parse_with_table(NonTerminal::StmtList, table));
                    }
                    NonTerminal::Stmt => {
                        children.push(self.parse_stmt());
                    }
                    NonTerminal::Expr => {
                        children.push(self.parse_with_table(NonTerminal::Expr, table));
                    }
                    NonTerminal::ExprTail => {
                        children.push(self.parse_with_table(NonTerminal::ExprTail, table));
                    }
                    NonTerminal::Term => {
                        children.push(self.parse_with_table(NonTerminal::Term, table));
                    }
                    NonTerminal::TermTail => {
                        children.push(self.parse_with_table(NonTerminal::TermTail, table));
                    }
                    NonTerminal::Factor => {
                        children.push(self.parse_with_table(NonTerminal::Factor, table));
                    }
                    NonTerminal::Atom => {
                        children.push(self.parse_atom());
                    }
                    NonTerminal::List => {
                        children.push(self.parse_list());
                    }
                    NonTerminal::Map => {
                        children.push(self.parse_map());
                    }
                }
            }
            ParseTreeNode::NonTerminal(nt, children)
        } else {
            self.errors.push(format!(
                "СИНТАКСИЧЕСКАЯ ОШИБКА [{}:{}]: неожиданный токен {:?}",
                token.line, token.col, token.token_type
            ));
            self.pos += 1;
            ParseTreeNode::NonTerminal(nt, vec![])
        }
    }

    fn parse_module_decl(&mut self) -> ParseTreeNode {
        let mut children = Vec::new();
        if let Some(t) = self.consume(TokenType::Keyword) {
            children.push(ParseTreeNode::Terminal(t));
        }
        if let Some(t) = self.consume(TokenType::LParen) {
            children.push(ParseTreeNode::Terminal(t));
        }
        if let Some(t) = self.consume(TokenType::Id) {
            children.push(ParseTreeNode::Terminal(t));
        }
        if let Some(t) = self.consume(TokenType::RParen) {
            children.push(ParseTreeNode::Terminal(t));
        }
        if let Some(t) = self.consume(TokenType::Dot) {
            children.push(ParseTreeNode::Terminal(t));
        }
        ParseTreeNode::NonTerminal(NonTerminal::ModuleDecl, children)
    }

    fn parse_export_decl(&mut self) -> ParseTreeNode {
        let mut children = Vec::new();
        if let Some(t) = self.consume(TokenType::Keyword) {
            children.push(ParseTreeNode::Terminal(t));
        }
        if let Some(t) = self.consume(TokenType::LParen) {
            children.push(ParseTreeNode::Terminal(t));
        }
        if let Some(t) = self.consume(TokenType::LBracket) {
            children.push(ParseTreeNode::Terminal(t));
        }
        while self.pos < self.tokens.len() - 1 {
            let t = self.current_token().clone();
            if t.token_type == TokenType::RBracket {
                break;
            }
            children.push(ParseTreeNode::Terminal(t));
            self.pos += 1;
        }
        if let Some(t) = self.consume(TokenType::RBracket) {
            children.push(ParseTreeNode::Terminal(t));
        }
        if let Some(t) = self.consume(TokenType::RParen) {
            children.push(ParseTreeNode::Terminal(t));
        }
        if let Some(t) = self.consume(TokenType::Dot) {
            children.push(ParseTreeNode::Terminal(t));
        }
        ParseTreeNode::NonTerminal(NonTerminal::ExportDecl, children)
    }

    fn parse_stmt(&mut self) -> ParseTreeNode {
        let token = self.current_token().clone();
        match token.token_type {
            TokenType::Keyword if token.lexeme == "define" => {
                let mut children = Vec::new();
                if let Some(t) = self.consume(TokenType::Keyword) {
                    children.push(ParseTreeNode::Terminal(t));
                }
                if let Some(t) = self.consume(TokenType::LParen) {
                    children.push(ParseTreeNode::Terminal(t));
                }
                if let Some(t) = self.consume(TokenType::Id) {
                    children.push(ParseTreeNode::Terminal(t));
                }
                if let Some(t) = self.consume(TokenType::Comma) {
                    children.push(ParseTreeNode::Terminal(t));
                }
                if let Some(t) = self.consume(TokenType::ConstString) {
                    children.push(ParseTreeNode::Terminal(t));
                }
                if let Some(t) = self.consume(TokenType::RParen) {
                    children.push(ParseTreeNode::Terminal(t));
                }
                if let Some(t) = self.consume(TokenType::Dot) {
                    children.push(ParseTreeNode::Terminal(t));
                }
                ParseTreeNode::NonTerminal(NonTerminal::Stmt, children)
            }
            TokenType::Id | TokenType::Keyword => {
                let mut children = Vec::new();
                children.push(ParseTreeNode::Terminal(token.clone()));
                self.pos += 1;

                if self.current_token().token_type == TokenType::LParen {
                    if let Some(t) = self.consume(TokenType::LParen) {
                        children.push(ParseTreeNode::Terminal(t));
                    }
                    if let Some(t) = self.consume(TokenType::RParen) {
                        children.push(ParseTreeNode::Terminal(t));
                    }
                }

                if self.current_token().token_type == TokenType::Arrow {
                    if let Some(t) = self.consume(TokenType::Arrow) {
                        children.push(ParseTreeNode::Terminal(t));
                    }
                }

                while self.pos < self.tokens.len() - 1 {
                    let t = self.current_token().clone();
                    if t.token_type == TokenType::Eof ||
                        (t.token_type == TokenType::Keyword && (t.lexeme == "end" || t.lexeme == "case")) {
                        break;
                    }
                    if t.token_type == TokenType::Dot {
                        children.push(ParseTreeNode::Terminal(t.clone()));
                        self.pos += 1;
                        break;
                    }
                    children.push(ParseTreeNode::Terminal(t.clone()));
                    self.pos += 1;
                }

                ParseTreeNode::NonTerminal(NonTerminal::Stmt, children)
            }
            _ => {
                let mut children = Vec::new();
                children.push(ParseTreeNode::Terminal(token.clone()));
                self.pos += 1;
                ParseTreeNode::NonTerminal(NonTerminal::Stmt, children)
            }
        }
    }

    fn parse_atom(&mut self) -> ParseTreeNode {
        let token = self.current_token().clone();
        if matches!(
            token.token_type,
            TokenType::Id | TokenType::ConstInt | TokenType::ConstFloat | TokenType::ConstString
        ) {
            self.pos += 1;
            ParseTreeNode::NonTerminal(NonTerminal::Atom, vec![ParseTreeNode::Terminal(token)])
        } else {
            self.pos += 1;
            ParseTreeNode::NonTerminal(NonTerminal::Atom, vec![])
        }
    }

    fn parse_list(&mut self) -> ParseTreeNode {
        let mut children = Vec::new();
        if let Some(t) = self.consume(TokenType::LBracket) {
            children.push(ParseTreeNode::Terminal(t));
        }
        while self.pos < self.tokens.len() - 1 {
            let t = self.current_token().clone();
            if t.token_type == TokenType::RBracket {
                break;
            }
            children.push(ParseTreeNode::Terminal(t.clone()));
            self.pos += 1;
        }
        if let Some(t) = self.consume(TokenType::RBracket) {
            children.push(ParseTreeNode::Terminal(t));
        }
        ParseTreeNode::NonTerminal(NonTerminal::List, children)
    }

    fn parse_map(&mut self) -> ParseTreeNode {
        let mut children = Vec::new();
        if let Some(t) = self.consume(TokenType::LBrace) {
            children.push(ParseTreeNode::Terminal(t));
        }
        while self.pos < self.tokens.len() - 1 {
            let t = self.current_token().clone();
            if t.token_type == TokenType::RBrace {
                break;
            }
            children.push(ParseTreeNode::Terminal(t.clone()));
            self.pos += 1;
        }
        if let Some(t) = self.consume(TokenType::RBrace) {
            children.push(ParseTreeNode::Terminal(t));
        }
        ParseTreeNode::NonTerminal(NonTerminal::Map, children)
    }

    fn parse_program(&mut self) -> ParseTreeNode {
        let table = Self::build_ll1_table();
        let mut children = Vec::new();

        // Parse module declaration
        if self.pos < self.tokens.len() {
            let t = self.current_token();
            if t.token_type == TokenType::Keyword && t.lexeme == "module" {
                children.push(self.parse_module_decl());
            }
        }

        // Parse export declaration
        while self.pos < self.tokens.len() - 1 {
            let t = self.current_token();
            if t.token_type == TokenType::Keyword && t.lexeme == "export" {
                children.push(self.parse_export_decl());
                break;
            }
            self.pos += 1;
        }

        // Parse define declarations and other statements using LL(1) table
        while self.pos < self.tokens.len() - 1 {
            let t = self.current_token();
            if t.token_type == TokenType::Eof {
                break;
            }
            if t.token_type == TokenType::Keyword && t.lexeme == "define" {
                children.push(self.parse_stmt());
            } else {
                // Use LL(1) table for other statements
                children.push(self.parse_with_table(NonTerminal::Stmt, &table));
            }
        }

        ParseTreeNode::NonTerminal(NonTerminal::Program, children)
    }
}

fn print_parse_tree(node: &ParseTreeNode, indent: usize) {
    let prefix = "  ".repeat(indent);
    match node {
        ParseTreeNode::Terminal(token) => {
            println!(
                "{}├─ {:?} ({}) [{}:{}]",
                prefix, token.token_type, token.lexeme, token.line, token.col
            );
        }
        ParseTreeNode::NonTerminal(nt, children) => {
            println!("{}├─ {:?}", prefix, nt);
            for child in children {
                print_parse_tree(child, indent + 1);
            }
        }
    }
}

fn main() {
    let args: Vec<String> = env::args().collect();

    if args.len() > 1 {
        let filename = &args[1];
        println!("Чтение из файла: {}", filename);

        match fs::read_to_string(filename) {
            Ok(content) => {
                let mut lexer = Lexer::new(content);
                let tokens = lexer.tokenize();

                println!("\n=== ЛЕКСИЧЕСКИЙ АНАЛИЗ ===");
                lexer.print_keywords();
                lexer.print_constants();
                lexer.print_delimiters();
                lexer.print_operators();
                lexer.print_errors();

                println!("\n=== СИНТАКСИ ЧЕСКИЙ АНАЛИЗ (LL(1) табличный метод) ===");
                let mut parser = Parser::new(tokens);
                let parse_tree = parser.parse_program();

                println!("\nДЕРЕВО РАЗБОРА:");
                println!("{}", "=".repeat(60));
                print_parse_tree(&parse_tree, 0);
                println!("{}", "=".repeat(60));

                if !parser.errors.is_empty() {
                    println!("\nСИНТАКСИЧЕСКИЕ ОШИБКИ ({}):", parser.errors.len());
                    println!("{}", "=".repeat(60));
                    for error in &parser.errors {
                        println!("{}", error);
                    }
                    println!("{}", "=".repeat(60));
                } else {
                    println!("\nСИНТАКСИЧЕСКИХ ОШИБОК НЕ ОБНАРУЖЕНО");
                }
            }
            Err(e) => {
                eprintln!("Ошибка чтения файла: {}", e);
            }
        }
    } else {
        println!("СИНТАКСИ ЧЕСКИЙ АНАЛИЗАТОР (LR3)");
        println!("Использование: lr3_parser <filename>");
    }
}
