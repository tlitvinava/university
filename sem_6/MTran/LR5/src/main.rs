use std::collections::{HashMap, HashSet};
use std::env;
use std::fmt;
use std::fs;

#[derive(Debug, Clone, Copy, PartialEq, Eq)]
enum TokenType {
    Id,
    Keyword,
    ConstInt,
    ConstFloat,
    ConstString,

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
    Hash,
    Eof,
    Error,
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

    fn add_delimiter(&mut self, delim: String) {
        if !self.delimiters.contains_key(&delim) {
            let idx = self.delimiters.len() + 1;
            self.delimiters.insert(delim.clone(), idx);
            self.delimiter_list.push(delim);
        }
    }

    fn add_operator(&mut self, op: String) {
        if !self.operators.contains_key(&op) {
            let idx = self.operators.len() + 1;
            self.operators.insert(op.clone(), idx);
            self.operator_list.push(op);
        }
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

    fn read_quoted_atom(&mut self, line: usize, col: usize) -> Result<String, String> {
        let mut atom = String::new();
        let mut escaped = false;

        while let Some(c) = self.peek() {
            if !escaped && c == '\'' {
                self.advance();
                return Ok(atom);
            } else if !escaped && c == '\\' {
                self.advance();
                escaped = true;
                continue;
            } else if escaped {
                match c {
                    'n' => atom.push('\n'),
                    't' => atom.push('\t'),
                    '\\' => atom.push('\\'),
                    '\'' => atom.push('\''),
                    _ => {
                        self.add_error(
                            format!("Неизвестная escape-последовательность в атоме: '\\{}'", c),
                            line,
                            col,
                        );
                        atom.push(c);
                    }
                }
                escaped = false;
                self.advance();
            } else {
                atom.push(c);
                self.advance();
            }
        }

        Err("Незакрытый атом (отсутствует закрывающая кавычка)".to_string())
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
            Some('#') => {
                self.advance();
                let op = "#".to_string();
                self.add_operator(op.clone());
                Token {
                    token_type: TokenType::Hash,
                    value: "#".to_string(),
                    lexeme: "#".to_string(),
                    line,
                    col,
                }
            }
            Some('=') => {
                self.advance();
                if self.peek() == Some('>') {
                    self.advance();
                    let op = "=>".to_string();
                    self.add_operator(op.clone());
                    Token {
                        token_type: TokenType::Arrow,
                        value: "=>".to_string(),
                        lexeme: "=>".to_string(),
                        line,
                        col,
                    }
                } else {
                    let op = "=".to_string();
                    self.add_operator(op.clone());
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
                    let op = "->".to_string();
                    self.add_operator(op.clone());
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
                    let op = "-".to_string();
                    self.add_operator(op.clone());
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
                    let op = "<=".to_string();
                    self.add_operator(op.clone());
                    Token {
                        token_type: TokenType::Le,
                        value: "<=".to_string(),
                        lexeme: "<=".to_string(),
                        line,
                        col,
                    }
                } else if self.peek() == Some('-') {
                    self.advance();
                    let op = "<-".to_string();
                    self.add_operator(op.clone());
                    Token {
                        token_type: TokenType::Arrow,
                        value: "<-".to_string(),
                        lexeme: "<-".to_string(),
                        line,
                        col,
                    }
                } else {
                    let op = "<".to_string();
                    self.add_operator(op.clone());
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
                    let op = ">=".to_string();
                    self.add_operator(op.clone());
                    Token {
                        token_type: TokenType::Ge,
                        value: ">=".to_string(),
                        lexeme: ">=".to_string(),
                        line,
                        col,
                    }
                } else {
                    let op = ">".to_string();
                    self.add_operator(op.clone());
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
                let delim = ":".to_string();
                self.add_delimiter(delim.clone());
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
                let delim = ".".to_string();
                self.add_delimiter(delim.clone());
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
                let delim = ",".to_string();
                self.add_delimiter(delim.clone());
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
                let delim = ";".to_string();
                self.add_delimiter(delim.clone());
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
                let op = "|".to_string();
                self.add_operator(op.clone());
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
                let delim = "(".to_string();
                self.add_delimiter(delim.clone());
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
                let delim = ")".to_string();
                self.add_delimiter(delim.clone());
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
                let delim = "[".to_string();
                self.add_delimiter(delim.clone());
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
                let delim = "]".to_string();
                self.add_delimiter(delim.clone());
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
                let delim = "{".to_string();
                self.add_delimiter(delim.clone());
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
                let delim = "}".to_string();
                self.add_delimiter(delim.clone());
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
                let op = "+".to_string();
                self.add_operator(op.clone());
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
                let op = "*".to_string();
                self.add_operator(op.clone());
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
                    let op = "/".to_string();
                    self.add_operator(op.clone());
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
                let op = "!".to_string();
                self.add_operator(op.clone());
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
                let op = "?".to_string();
                self.add_operator(op.clone());
                Token {
                    token_type: TokenType::Question,
                    value: "?".to_string(),
                    lexeme: "?".to_string(),
                    line,
                    col,
                }
            }
            Some('$') => {
                self.advance();
                if let Some(c) = self.peek() {
                    let ch = if c == '\\' {
                        self.advance();
                        match self.peek() {
                            Some('n') => {
                                self.advance();
                                '\n'
                            }
                            Some('t') => {
                                self.advance();
                                '\t'
                            }
                            Some('r') => {
                                self.advance();
                                '\r'
                            }
                            Some('\\') => {
                                self.advance();
                                '\\'
                            }
                            Some('\'') => {
                                self.advance();
                                '\''
                            }
                            Some(c) => {
                                self.advance();
                                c
                            }
                            None => {
                                self.add_error("Незавершенный escape-символ в литерале $".to_string(), line, col);
                                return Token {
                                    token_type: TokenType::Error,
                                    value: "ERROR".to_string(),
                                    lexeme: "ERROR".to_string(),
                                    line,
                                    col,
                                };
                            }
                        }
                    } else {
                        self.advance();
                        c
                    };
                    let idx = self.add_constant(format!("${}", ch), "CHAR".to_string());
                    Token {
                        token_type: TokenType::ConstInt,
                        value: format!("<CONST,{}>", idx),
                        lexeme: format!("${}", ch),
                        line,
                        col,
                    }
                } else {
                    self.add_error("Литерал $ должен содержать символ после $".to_string(), line, col);
                    Token {
                        token_type: TokenType::Error,
                        value: "ERROR".to_string(),
                        lexeme: "ERROR".to_string(),
                        line,
                        col,
                    }
                }
            }
            Some('"') => {
                self.advance();
                match self.read_string(line, col) {
                    Ok(s) => {
                        let idx = self.add_constant(format!("\"{}\"", s), "STRING".to_string());
                        Token {
                            token_type: TokenType::ConstString,
                            value: format!("<STRING,{}>", idx),
                            lexeme: format!("\"{}\"", s),
                            line,
                            col,
                        }
                    }
                    Err(err) => {
                        self.add_error(err, line, col);
                        Token {
                            token_type: TokenType::Error,
                            value: "ERROR".to_string(),
                            lexeme: "ERROR".to_string(),
                            line,
                            col,
                        }
                    }
                }
            }
            Some('\'') => {
                self.advance();
                match self.read_quoted_atom(line, col) {
                    Ok(atom) => {
                        let idx = self.add_constant(format!("'{}'", atom), "ATOM".to_string());
                        Token {
                            token_type: TokenType::ConstString,
                            value: format!("<ATOM,{}>", idx),
                            lexeme: format!("'{}'", atom),
                            line,
                            col,
                        }
                    }
                    Err(err) => {
                        self.add_error(err, line, col);
                        Token {
                            token_type: TokenType::Error,
                            value: "ERROR".to_string(),
                            lexeme: "ERROR".to_string(),
                            line,
                            col,
                        }
                    }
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
                    token_type: TokenType::Error,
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

    fn print_keywords(&self) {
        println!("\nТАБЛИЦА КЛЮЧЕВЫХ СЛОВ");
        println!("{:^6} {:<30}", "#", "Keyword");
        // println!("{}", "-".repeat(38));
        for (i, kw) in self.keyword_list.iter().enumerate() {
            println!("{:^6} {:<30}", i + 1, kw);
        }
    }

    fn print_constants(&self) {
        println!("\nТАБЛИЦА ИМЕН");
        println!("{:^6} {:<30} {:<12}", "#", "Name", "Type");
        // println!("{}", "-".repeat(52));
        for (i, (name, tp)) in self.constants.iter().enumerate() {
            println!("{:^6} {:<30} {:<12}", i + 1, name, tp);
        }
    }

    fn print_delimiters(&self) {
        println!("\nТАБЛИЦА РАЗДЕЛИТЕЛЕЙ");
        println!("{:^6} {:<20}", "#", "Delimiter");
        // println!("{}", "-".repeat(28));
        for (i, delim) in self.delimiter_list.iter().enumerate() {
            println!("{:^6} {:<20}", i + 1, delim);
        }
    }

    fn print_operators(&self) {
        println!("\nТАБЛИЦА ОПЕРАТОРОВ");
        println!("{:^6} {:<20}", "#", "Operator");
        // println!("{}", "-".repeat(28));
        for (i, op) in self.operator_list.iter().enumerate() {
            println!("{:^6} {:<20}", i + 1, op);
        }
    }

    fn print_errors(&self) {
        if self.errors.is_empty() {
            println!("\nЛЕКСИЧЕСКИХ ОШИБОК НЕ ОБНАРУЖЕНО");
        } else {
            println!("\nОБНАРУЖЕНЫ ЛЕКСИЧЕСКИЕ ОШИБКИ ({}):", self.errors.len());
            // println!("{}", "=".repeat(60));
            for error in &self.errors {
                println!("{}", error);
            }
            // println!("{}", "=".repeat(60));
        }
    }
}

fn print_tokens(tokens: &[Token]) {
    print!("\nЛЕКСЕМЫ: ");
    for t in tokens {
        if t.token_type == TokenType::Eof {
            print!("<EOF>");
        } else {
            print!("{} ", t.value);
        }
    }
    println!();

    println!("\nТАБЛИЦА ТОКЕНОВ:");
    println!(
        "{:^8} {:^20} {:^30} {:^8} {:^8}",
        "#", "ТИП", "ЗНАЧЕНИЕ", "СТР", "КОЛ"
    );
    // println!("{}", "-".repeat(80));

    for (i, t) in tokens.iter().enumerate() {
        let type_str = format!("{:?}", t.token_type);
        println!(
            "{:^8} {:^20} {:^30} {:^8} {:^8}",
            i + 1,
            if type_str.len() > 20 {
                &type_str[..17]
            } else {
                &type_str
            },
            t.value,
            t.line,
            t.col
        );
    }
}

// ==================== СИНТАКСИЧЕСКИЙ АНАЛИЗАТОР (LL(1)) ====================

#[derive(Debug, Clone)]
enum ASTNode {
    Assignment { id: String, expr: Box<ASTNode> },
    BinOp { op: String, left: Box<ASTNode>, right: Box<ASTNode> },
    Id(String),
    Const(String),
    StringLit(String),
    List(Vec<ASTNode>),
    Tuple(Vec<ASTNode>),
    Map(Vec<(ASTNode, ASTNode)>),
    Call { module: Option<String>, func: String, args: Vec<ASTNode> },
    Case { expr: Box<ASTNode>, clauses: Vec<(ASTNode, Box<ASTNode>)> },
    Fun { args: Vec<String>, body: Box<ASTNode> },
    Attribute { name: String, args: Vec<ASTNode> },
    Export(Vec<(String, usize)>),
    Define { name: String, value: Box<ASTNode> },
    MacroVar(String),
    FunctionDef { name: String, args: Vec<String>, body: Vec<ASTNode> },
    Condition { op: String, left: Box<ASTNode>, right: Box<ASTNode> },
    Seq(Vec<ASTNode>),
    Import { module: String, functions: Vec<(String, usize)> },
    Error,
}

impl ASTNode {
    fn print(&self, prefix: &str, is_last: bool) {
        let connector = if is_last { "└─ " } else { "├─ " };
        let cp = format!("{}│   ", prefix);
        let lp = format!("{}    ", prefix);
        match self {
            ASTNode::Assignment { id, expr } => {
                println!("{}└─ =", prefix);
                println!("{}   └─ ID: {}", cp, id);
                expr.print(&lp, true);
            }
            ASTNode::BinOp { op, left, right } => {
                println!("{}{}{}", prefix, connector, op);
                left.print(&cp, false);
                right.print(&lp, true);
            }
            ASTNode::Condition { op, left, right } => {
                println!("{}{}{} (сравнение)", prefix, connector, op);
                left.print(&cp, false);
                right.print(&lp, true);
            }
            ASTNode::Id(name) => {
                println!("{}└─ ID: {}", prefix, name);
            }
            ASTNode::Const(val) => {
                println!("{}└─ CONST: {}", prefix, val);
            }
            ASTNode::StringLit(s) => {
                println!("{}└─ STRING: \"{}\"", prefix, s);
            }
            ASTNode::List(items) => {
                println!("{}{}list [{}]", prefix, connector, items.len());
                for (i, item) in items.iter().enumerate() {
                    item.print(&lp, i == items.len() - 1);
                }
            }
            ASTNode::Tuple(items) => {
                println!("{}{}tuple {{{}}}", prefix, connector, items.len());
                for (i, item) in items.iter().enumerate() {
                    item.print(&lp, i == items.len() - 1);
                }
            }
            ASTNode::Map(pairs) => {
                println!("{}{}map #{{{}}}", prefix, connector, pairs.len());
                let last_idx = pairs.len().saturating_sub(1);
                for (i, (k, v)) in pairs.iter().enumerate() {
                    let pair_conn = if i == last_idx { "└─ " } else { "├─ " };
                    let child_prefix = if i == last_idx { "   " } else { "│  " };
                    println!("{}   {}пара {}:", lp, pair_conn, i + 1);
                    println!("{}   {}  ├─ ключ:", lp, child_prefix);
                    k.print(&format!("{}   {}  │  ", lp, child_prefix), true);
                    println!("{}   {}  └─ значение:", lp, child_prefix);
                    v.print(&format!("{}   {}     ", lp, child_prefix), true);
                }
            }
            ASTNode::Call { module, func, args } => {
                let name = match module {
                    Some(m) => format!("{}:{}", m, func),
                    None => func.clone(),
                };
                println!("{}{}вызов: {} ({})", prefix, connector, name, args.len());
                for (i, arg) in args.iter().enumerate() {
                    arg.print(&lp, i == args.len() - 1);
                }
            }
            ASTNode::Case { expr, clauses } => {
                println!("{}{}case ({} clauses)", prefix, connector, clauses.len());
                println!("{}   └─ выражение:", lp);
                expr.print(&format!("{}      ", lp), true);
                for (i, (pat, body)) in clauses.iter().enumerate() {
                    println!("{}   ├─ clause {}: pattern = ", lp, i + 1);
                    pat.print(&format!("{}   │   ", lp), false);
                    body.print(&format!("{}   │   ", lp), true);
                }
            }
            ASTNode::Fun { args, body } => {
                println!("{}{}fun ({})", prefix, connector, args.len());
                println!("{}   └─ тело:", lp);
                body.print(&format!("{}      ", lp), true);
            }
            ASTNode::Attribute { name, args } => {
                println!("{}{}-{}({})", prefix, connector, name, args.len());
            }
            ASTNode::MacroVar(name) => {
                println!("{}└─ ?{}", prefix, name);
            }
            ASTNode::FunctionDef { name, args, body } => {
                println!("{}{}функция: {}({})", prefix, connector, name, args.join(", "));
                if body.len() == 1 {
                    println!("{}   └─ тело:", lp);
                    body[0].print(&format!("{}      ", lp), true);
                } else {
                    println!("{}   └─ тело ({} выражения):", lp, body.len());
                    for (i, expr) in body.iter().enumerate() {
                        expr.print(&format!("{}   {}  ", lp, if i == body.len() - 1 { " " } else { "│" }), i == body.len() - 1);
                    }
                }
            }
            ASTNode::Seq(items) => {
                println!("{}{}seq ({} выражений)", prefix, connector, items.len());
                for (i, item) in items.iter().enumerate() {
                    item.print(&lp, i == items.len() - 1);
                }
            }
            ASTNode::Export(items) => {
                println!("{}{}export {:?}", prefix, connector, items);
            }
            ASTNode::Define { name, value } => {
                println!("{}{}define: {}", prefix, connector, name);
                println!("{}   └─ значение:", lp);
                value.print(&format!("{}      ", lp), true);
            }
            ASTNode::Import { module, functions } => {
                println!("{}{}import: {}", prefix, connector, module);
                println!("{}   └─ функции: {:?}", lp, functions);
            }
            ASTNode::Error => {
                println!("{}└─ ERROR", prefix);
            }
        }
    }

    fn print_tree(&self) {
        println!("\nДЕРЕВО РАЗБОРА:");
        // println!("{}", "=".repeat(50));
        self.print("", true);
        // println!("{}", "=".repeat(50));
    }
}

struct Parser {
    tokens: Vec<Token>,
    pos: usize,
    errors: Vec<String>,
}

impl Parser {
    fn new(tokens: Vec<Token>) -> Self {
        Parser { tokens, pos: 0, errors: Vec::new() }
    }

    fn current(&self) -> &Token {
        self.tokens.get(self.pos).unwrap()
    }

    fn peek(&self, ahead: usize) -> Option<&Token> {
        self.tokens.get(self.pos + ahead)
    }

    fn expect(&mut self, tt: TokenType, msg: &str) -> bool {
        if self.current().token_type == tt {
            self.pos += 1;
            true
        } else {
            self.errors.push(format!(
                "{}: получен {:?} ({}) в [{}:{}]",
                msg, self.current().token_type, self.current().lexeme,
                self.current().line, self.current().col
            ));
            false
        }
    }

    fn skip_errors(&mut self) {
        let mut depth = 0;
        let start_pos = self.pos;
        
        while self.pos < self.tokens.len() {
            let tt = self.current().token_type;
            if tt == TokenType::Eof { 
                break; 
            }
            
            if tt == TokenType::Semicolon || tt == TokenType::Dot {
                self.pos += 1;
                if depth == 0 {
                    break;
                }
            } 
            else if tt == TokenType::LParen || tt == TokenType::LBracket || tt == TokenType::LBrace {
                depth += 1;
                self.pos += 1;
            }
            else if tt == TokenType::RParen || tt == TokenType::RBracket || tt == TokenType::RBrace {
                if depth > 0 {
                    depth -= 1;
                }
                self.pos += 1;
            }
            else {
                self.pos += 1;
            }
        }
        
        if self.pos == start_pos {
            self.pos += 1;
        }
    }

    fn parse_comma_separated<F>(&mut self, open: TokenType, close: TokenType, parser: F) -> Vec<ASTNode>
    where
        F: Fn(&mut Parser) -> ASTNode,
    {
        let mut items = Vec::new();
        
        if !self.expect(open, &format!("Ожидался {:?}", open)) {
            return items;
        }
        
        let mut first = true;
        loop {
            if self.pos >= self.tokens.len() {
                self.errors.push("Неожиданный конец файла".to_string());
                break;
            }
            
            if self.current().token_type == close {
                self.pos += 1;
                break;
            }
            
            if !first {
                if self.current().token_type == TokenType::Comma {
                    self.pos += 1;
                } else {
                    break;
                }
            }
            first = false;
            
            if self.pos >= self.tokens.len() {
                break;
            }
            
            if self.current().token_type == close {
                self.pos += 1;
                break;
            }
            
            items.push(parser(self));
        }
        
        items
    }

    fn parse_qualified_call(&mut self, module: String) -> Option<ASTNode> {
        if self.pos < self.tokens.len() && self.current().token_type == TokenType::Colon {
            self.pos += 1;
            if self.pos < self.tokens.len() && self.current().token_type == TokenType::Id {
                let func = self.current().lexeme.clone();
                self.pos += 1;
                let args = if self.pos < self.tokens.len() && self.current().token_type == TokenType::LParen {
                    self.parse_comma_separated(TokenType::LParen, TokenType::RParen, |p| p.parse_arith())
                } else {
                    Vec::new()
                };
                return Some(ASTNode::Call {
                    module: Some(module),
                    func,
                    args,
                });
            }
        }
        None
    }

    fn parse_seq(&mut self) -> Vec<ASTNode> {
        let mut items = Vec::new();
        loop {
            let save = self.pos;
            match self.parse_stmt() {
                Some(node) => items.push(node),
                None => { 
                    self.pos = save;
                    if self.pos < self.tokens.len() && self.current().token_type != TokenType::Eof {
                        self.skip_errors();
                        continue;
                    }
                    break;
                }
            }
            if self.pos >= self.tokens.len() { break; }
            match self.current().token_type {
                TokenType::Comma | TokenType::Semicolon => {
                    self.pos += 1;
                }
                TokenType::Dot => {
                    self.pos += 1;
                    break;
                }
                TokenType::Eof => break,
                _ => {
                    // Grammar: body = body-item *( Comma body-item ) [ error-break *( Comma body-item ) ]
                    // After error-break (Id Assign Error, no trailing comma) continue parsing body items
                    let is_error_break = if let Some(ASTNode::Assignment { expr: last_expr, .. }) = items.last() {
                        matches!(last_expr.as_ref(), ASTNode::Error)
                    } else {
                        false
                    };
                    if is_error_break {
                        // no separator after error-break — continue loop without advancing
                    } else {
                        break;
                    }
                }
            }
        }
        items
    }

    fn parse_stmt(&mut self) -> Option<ASTNode> {
        if self.pos >= self.tokens.len() || self.current().token_type == TokenType::Eof {
            return None;
        }
        
        if self.current().token_type == TokenType::Minus {
            if let Some(attr) = self.try_parse_attr() {
                return Some(attr);
            }
            return None;
        }
        
        if self.current().token_type == TokenType::Keyword {
            let kw = self.current().value.clone();
            if kw == "case" {
                return Some(self.parse_case_expr());
            }
            if kw == "fun" {
                return Some(self.parse_fun_expr());
            }
        }
        
        if self.current().token_type == TokenType::Id {
            let save = self.pos;
            let id_name = self.current().lexeme.clone();
            self.pos += 1;

            if self.pos < self.tokens.len() && self.current().token_type == TokenType::Assign {
                self.pos += 1;
                let expr = self.parse_arith();
                return Some(ASTNode::Assignment { id: id_name, expr: Box::new(expr) });
            }
            
            if self.pos < self.tokens.len() && self.current().token_type == TokenType::LParen {
                return Some(self.parse_func_def_with_name(id_name));
            }
            
            if let Some(call) = self.parse_qualified_call(id_name.clone()) {
                return Some(call);
            }
            
            if self.pos < self.tokens.len() && self.current().token_type == TokenType::LParen {
                let args = self.parse_comma_separated(TokenType::LParen, TokenType::RParen, |p| p.parse_arith());
                return Some(ASTNode::Call {
                    module: None,
                    func: id_name,
                    args,
                });
            }
            
            if self.pos < self.tokens.len() && self.current().token_type == TokenType::Arrow
                && self.current().value == "=>"
            {
                self.pos = save;
                return Some(self.parse_arith());
            }
            
            self.pos = save;
            return Some(self.parse_arith());
        }
        
        Some(self.parse_arith())
    }

    fn try_parse_attr(&mut self) -> Option<ASTNode> {
        let save = self.pos;
        if self.current().token_type != TokenType::Minus { return None; }
        self.pos += 1;
        if self.current().token_type != TokenType::Keyword {
            self.pos = save; return None;
        }
        let kw = self.current().value.clone();
        self.pos += 1;

        match kw.as_str() {
            "module" => {
                let args = self.parse_comma_separated(TokenType::LParen, TokenType::RParen, |p| p.parse_arith());
                self.expect(TokenType::Dot, "Ожидалась . после -module(...)");
                Some(ASTNode::Attribute { name: "module".into(), args })
            }
            "export" => {
                let args = self.parse_comma_separated(TokenType::LParen, TokenType::RParen, |p| p.parse_arith());
                self.expect(TokenType::Dot, "Ожидалась .");
                Some(ASTNode::Attribute { name: "export".into(), args })
            }
            "import" => {
                let args = self.parse_comma_separated(TokenType::LParen, TokenType::RParen, |p| p.parse_arith());
                self.expect(TokenType::Dot, "Ожидалась .");
                
                if args.len() >= 2 {
                    if let ASTNode::Const(module) = &args[0] {
                        let module_name = module.trim_matches('\'').to_string();
                        let mut functions = Vec::new();
                        
                        if let ASTNode::List(funcs) = &args[1] {
                            for func in funcs {
                                if let ASTNode::Const(f) = func {
                                    if let Some((name, arity)) = f.split_once('/') {
                                        if let Ok(arity_num) = arity.parse::<usize>() {
                                            functions.push((name.to_string(), arity_num));
                                        }
                                    }
                                }
                            }
                        }
                        
                        return Some(ASTNode::Import { module: module_name, functions });
                    }
                }
                Some(ASTNode::Attribute { name: "import".into(), args })
            }
            "define" => {
                self.expect(TokenType::LParen, "Ожидалась ( после -define");
                let name_tok = self.current().clone();
                self.pos += 1;
                self.expect(TokenType::Comma, "Ожидалась ,");
                let val = self.parse_arith();
                self.expect(TokenType::RParen, "Ожидалась )");
                self.expect(TokenType::Dot, "Ожидалась .");
                Some(ASTNode::Define {
                    name: name_tok.lexeme,
                    value: Box::new(val),
                })
            }
            _ => {
                let args = self.parse_comma_separated(TokenType::LParen, TokenType::RParen, |p| p.parse_arith());
                self.expect(TokenType::Dot, "Ожидалась .");
                Some(ASTNode::Attribute { name: kw, args })
            }
        }
    }

    fn parse_func_def_with_name(&mut self, name: String) -> ASTNode {
        let args = self.parse_id_list();
        
        if self.pos < self.tokens.len()
            && self.current().token_type == TokenType::Arrow
            && self.current().value == "->"
        {
            self.pos += 1;
        } else {
            self.errors.push("Ожидался -> после (...)".into());
        }
        
        let body = self.parse_seq();
        if self.pos < self.tokens.len() && self.current().token_type == TokenType::Dot {
            self.pos += 1;
        }
        ASTNode::FunctionDef { name, args, body }
    }

    fn parse_id_list(&mut self) -> Vec<String> {
        let mut ids = Vec::new();
        if !self.expect(TokenType::LParen, "Ожидалась (") {
            return ids;
        }
        
        while self.pos < self.tokens.len() && self.current().token_type != TokenType::RParen {
            if self.current().token_type == TokenType::Id {
                ids.push(self.current().lexeme.clone());
                self.pos += 1;
            }
            if self.pos < self.tokens.len() && self.current().token_type == TokenType::Comma {
                self.pos += 1;
            } else {
                break;
            }
        }
        self.expect(TokenType::RParen, "Ожидалась )");
        ids
    }

    fn parse_arith(&mut self) -> ASTNode {
        let left = self.parse_arith_add();
        if self.pos < self.tokens.len() {
            let tt = self.current().token_type;
            if tt == TokenType::Gt || tt == TokenType::Lt
                || tt == TokenType::Le || tt == TokenType::Ge
                || (tt == TokenType::Assign && self.current().value == "=")
                || (tt == TokenType::Exclamation && self.current().value == "!")
            {
                let op = self.current().lexeme.clone();
                self.pos += 1;
                let right = self.parse_arith_add();
                return ASTNode::Condition {
                    op,
                    left: Box::new(left),
                    right: Box::new(right),
                };
            }
        }
        left
    }

    fn parse_arith_add(&mut self) -> ASTNode {
        let mut left = self.parse_arith_mul();
        loop {
            if self.pos >= self.tokens.len() { break; }
            let tt = self.current().token_type;
            if tt != TokenType::Plus && tt != TokenType::Minus { break; }
            let op = self.current().lexeme.clone();
            self.pos += 1;
            let right = self.parse_arith_mul();
            left = ASTNode::BinOp { op, left: Box::new(left), right: Box::new(right) };
        }
        left
    }

    fn parse_arith_mul(&mut self) -> ASTNode {
        let mut left = self.parse_factor();
        loop {
            if self.pos >= self.tokens.len() { break; }
            let tt = self.current().token_type;
            if tt != TokenType::Mul && tt != TokenType::Div { break; }
            let op = self.current().lexeme.clone();
            self.pos += 1;
            let right = self.parse_factor();
            left = ASTNode::BinOp { op, left: Box::new(left), right: Box::new(right) };
        }
        left
    }

    fn parse_factor(&mut self) -> ASTNode {
        if self.pos >= self.tokens.len() {
            return ASTNode::Const("ERROR".into());
        }
        let token = self.current().clone();
        match token.token_type {
            TokenType::LParen => {
                self.pos += 1;
                let expr = self.parse_arith();
                self.expect(TokenType::RParen, "Ожидалась )");
                expr
            }
            TokenType::LBracket => {
                let items = self.parse_comma_separated(TokenType::LBracket, TokenType::RBracket, |p| p.parse_arith());
                ASTNode::List(items)
            }
            TokenType::LBrace => {
                let items = self.parse_comma_separated(TokenType::LBrace, TokenType::RBrace, |p| p.parse_arith());
                ASTNode::Tuple(items)
            }
            TokenType::Hash => {
                self.pos += 1;
                if self.pos >= self.tokens.len() || self.current().token_type != TokenType::LBrace {
                    self.errors.push("Ожидался { после #".to_string());
                    return ASTNode::Error;
                }
                self.pos += 1;
                
                let mut pairs = Vec::new();
                let mut first = true;
                loop {
                    if self.pos >= self.tokens.len() { break; }
                    if self.current().token_type == TokenType::RBrace {
                        self.pos += 1; break;
                    }
                    if !first && self.current().token_type == TokenType::Comma {
                        self.pos += 1;
                    }
                    first = false;
                    if self.pos >= self.tokens.len() { break; }
                    if self.current().token_type == TokenType::RBrace {
                        self.pos += 1; break;
                    }
                    let key = self.parse_arith();
                    if self.pos < self.tokens.len()
                        && self.current().token_type == TokenType::Arrow
                        && self.current().value == "=>"
                    {
                        self.pos += 1;
                    } else {
                        self.errors.push("Ожидался => в map".to_string());
                    }
                    let val = self.parse_arith();
                    pairs.push((key, val));
                }
                ASTNode::Map(pairs)
            }
            TokenType::Question => {
                self.pos += 1;
                let name = if self.current().token_type == TokenType::Id {
                    let n = self.current().lexeme.clone();
                    self.pos += 1; n
                } else {
                    "?".into()
                };
                ASTNode::MacroVar(name)
            }
            TokenType::ConstInt | TokenType::ConstFloat => {
                self.pos += 1;
                ASTNode::Const(token.lexeme)
            }
            TokenType::ConstString => {
                self.pos += 1;
                if token.value.starts_with("<ATOM") {
                    ASTNode::Const(token.lexeme)
                } else {
                    ASTNode::StringLit(token.lexeme.trim_matches('"').to_string())
                }
            }
            TokenType::Id => {
                self.pos += 1;
                let id_name = token.lexeme.clone();

                if let Some(call) = self.parse_qualified_call(id_name.clone()) {
                    return call;
                }

                if self.pos < self.tokens.len() && self.current().token_type == TokenType::LParen {
                    let args = self.parse_comma_separated(TokenType::LParen, TokenType::RParen, |p| p.parse_arith());
                    return ASTNode::Call { module: None, func: id_name, args };
                }
                ASTNode::Id(id_name)
            }
            TokenType::Keyword => {
                let kw = token.value.clone();
                self.pos += 1;
                if kw == "fun" {
                    let args = self.parse_id_list();
                    if self.pos < self.tokens.len()
                        && self.current().token_type == TokenType::Arrow
                        && self.current().value == "->"
                    {
                        self.pos += 1;
                    }
                    let body = self.parse_expr_seq_until_end();
                    if self.pos < self.tokens.len() && self.current().value == "end" {
                        self.pos += 1;
                    }
                    ASTNode::Fun { args, body: Box::new(body) }
                } else if kw == "true" || kw == "false" {
                    ASTNode::Const(kw.to_uppercase())
                } else {
                    self.errors.push(format!(
                        "Неожиданное ключевое слово '{}' в [{}:{}]",
                        kw, token.line, token.col
                    ));
                    ASTNode::Error
                }
            }
            TokenType::Error => {
                let err_line = token.line;
                self.pos += 1;
                // Grammar: assignment = Id Assign ( expr / Error [ Id ] )
                // Consume optional Id on the same line (e.g. `#invalid` → Error + Id("invalid"))
                if self.pos < self.tokens.len()
                    && self.current().token_type == TokenType::Id
                    && self.current().line == err_line
                {
                    self.pos += 1;
                }
                ASTNode::Error
            }
            _ => {
                self.pos += 1;
                self.errors.push(format!(
                    "Неожиданный токен {:?} ({}) в [{}:{}]",
                    token.token_type, token.lexeme, token.line, token.col
                ));
                ASTNode::Error
            }
        }
    }

    fn parse_case_expr(&mut self) -> ASTNode {
        if self.current().value == "case" { 
            self.pos += 1; 
        }
        let expr = self.parse_arith();
        if self.pos < self.tokens.len() && self.current().value == "of" {
            self.pos += 1;
        }
        let mut clauses = Vec::new();
        loop {
            if self.pos >= self.tokens.len() { break; }
            if self.current().token_type == TokenType::Keyword && self.current().value == "end" {
                self.pos += 1; break;
            }
            let pat = self.parse_pattern_node();
            if self.pos < self.tokens.len()
                && self.current().token_type == TokenType::Arrow
                && self.current().value == "->"
            {
                self.pos += 1;
            }
            let body = self.parse_arith();
            clauses.push((pat, Box::new(body)));
            if self.pos < self.tokens.len() && self.current().token_type == TokenType::Semicolon {
                self.pos += 1;
            }
        }
        ASTNode::Case { expr: Box::new(expr), clauses }
    }

    fn parse_fun_expr(&mut self) -> ASTNode {
        if self.current().value == "fun" { 
            self.pos += 1; 
        }
        let args = self.parse_id_list();
        if self.pos < self.tokens.len()
            && self.current().token_type == TokenType::Arrow
            && self.current().value == "->"
        {
            self.pos += 1;
        }
        let body = self.parse_expr_seq_until_end();
        if self.pos < self.tokens.len() && self.current().value == "end" {
            self.pos += 1;
        }
        ASTNode::Fun { args, body: Box::new(body) }
    }

    fn parse_expr_seq_until_end(&mut self) -> ASTNode {
        let mut items = vec![self.parse_arith()];
        loop {
            if self.pos >= self.tokens.len() { break; }
            if self.current().token_type == TokenType::Comma {
                self.pos += 1;
                if self.pos < self.tokens.len() && self.current().value == "end" { break; }
                items.push(self.parse_arith());
            } else {
                break;
            }
        }
        if items.len() == 1 {
            items.into_iter().next().unwrap()
        } else {
            ASTNode::Seq(items)
        }
    }

    fn parse_pattern_node(&mut self) -> ASTNode {
        let token = self.current().clone();
        match token.token_type {
            TokenType::Id => {
                self.pos += 1;
                ASTNode::Id(token.lexeme)
            }
            TokenType::ConstInt | TokenType::ConstFloat => {
                self.pos += 1;
                ASTNode::Const(token.lexeme)
            }
            TokenType::Keyword if token.value == "true" || token.value == "false" => {
                self.pos += 1;
                ASTNode::Const(token.value.to_uppercase())
            }
            TokenType::LParen => {
                let items = self.parse_comma_separated(TokenType::LParen, TokenType::RParen, |p| p.parse_pattern_node());
                ASTNode::Tuple(items)
            }
            TokenType::LBracket => {
                let items = self.parse_comma_separated(TokenType::LBracket, TokenType::RBracket, |p| p.parse_pattern_node());
                ASTNode::List(items)
            }
            _ => {
                self.pos += 1;
                ASTNode::Id(format!("{:?}", token.token_type))
            }
        }
    }

    fn parse_all(&mut self) -> Vec<ASTNode> {
        let mut nodes = Vec::new();
        while self.pos < self.tokens.len() && self.current().token_type != TokenType::Eof {
            match self.parse_stmt() {
                Some(node) => nodes.push(node),
                None => {
                    self.errors.push(format!(
                        "Не удалось разобрать токен {:?} ({}) в [{}:{}]",
                        self.current().token_type, self.current().lexeme,
                        self.current().line, self.current().col
                    ));
                    self.skip_errors();
                }
            }
        }
        nodes
    }

    fn parse(&mut self) -> Option<ASTNode> {
        if self.tokens.len() < 2 { return None; }
        let nodes = self.parse_all();
        if nodes.is_empty() { return None; }
        Some(if nodes.len() == 1 {
            nodes.into_iter().next().unwrap()
        } else {
            ASTNode::Seq(nodes)
        })
    }

    fn print_parse_errors(&self) {
        if self.errors.is_empty() {
            println!("\nСИНТАКСИЧЕСКИХ ОШИБОК НЕ ОБНАРУЖЕНО");
        } else {
            println!("\nОБНАРУЖЕНЫ СИНТАКСИЧЕСКИЕ ОШИБКИ ({}):", self.errors.len());
            // println!("{}", "=".repeat(60));
            for error in &self.errors {
                println!("{}", error);
            }
            // println!("{}", "=".repeat(60));
        }
    }
}

// ==================== СЕМАНТИЧЕСКИЙ АНАЛИЗАТОР (ЭТАП 4) ====================

#[derive(Debug, Clone)]
struct FunctionInfo {
    arity: usize,
    defined: bool,
    line: usize,
}

#[derive(Debug, Clone)]
struct SemanticError {
    message: String,
    line: usize,
}

struct SemanticAnalyzer {
    functions: HashMap<String, FunctionInfo>,
    macros: HashMap<String, ()>,
    scopes: Vec<HashMap<String, usize>>,
    module_name: Option<String>,
    exported: HashSet<String>,
    errors: Vec<SemanticError>,
    warnings: Vec<SemanticError>,
}

impl SemanticAnalyzer {
    fn new() -> Self {
        SemanticAnalyzer {
            functions: HashMap::new(),
            macros: HashMap::new(),
            scopes: Vec::new(),
            module_name: None,
            exported: HashSet::new(),
            errors: Vec::new(),
            warnings: Vec::new(),
        }
    }

    fn error(&mut self, msg: &str, line: usize) {
        self.errors.push(SemanticError {
            message: msg.to_string(),
            line,
        });
    }

    fn warning(&mut self, msg: &str, line: usize) {
        self.warnings.push(SemanticError {
            message: msg.to_string(),
            line,
        });
    }

    fn push_scope(&mut self) {
        self.scopes.push(HashMap::new());
    }

    fn pop_scope(&mut self) {
        self.scopes.pop();
    }

    fn bind_var(&mut self, name: &str, line: usize) {
        if let Some(scope) = self.scopes.last_mut() {
            scope.insert(name.to_string(), line);
        }
    }

    fn is_var_bound(&self, name: &str) -> bool {
        self.scopes.iter().rev().any(|scope| scope.contains_key(name))
    }

    fn is_erlang_variable_name(name: &str) -> bool {
        name.chars()
            .next()
            .map_or(false, |c| c.is_uppercase() || c == '_')
    }

    fn bind_pattern(&mut self, pat: &ASTNode) {
        match pat {
            ASTNode::Id(name) if Self::is_erlang_variable_name(name) && name != "_" => {
                self.bind_var(name, 0);
            }
            ASTNode::Tuple(items) | ASTNode::List(items) | ASTNode::Seq(items) => {
                for item in items {
                    self.bind_pattern(item);
                }
            }
            ASTNode::Map(pairs) => {
                for (k, v) in pairs {
                    self.bind_pattern(k);
                    self.bind_pattern(v);
                }
            }
            _ => {}
        }
    }

    // Этап 1: первый проход, сбор определений функций и макросов.
    fn collect_definitions(&mut self, nodes: &[ASTNode]) {
        for node in nodes {
            match node {
                ASTNode::FunctionDef { name, args, .. } => {
                    let key = format!("{}/{}", name, args.len());
                    if self.functions.contains_key(&key) {
                        self.error(&format!("Функция {} определена повторно", key), 0);
                    } else {
                        self.functions.insert(
                            key,
                            FunctionInfo {
                                arity: args.len(),
                                defined: true,
                                line: 0,
                            },
                        );
                    }
                }
                ASTNode::Define { name, .. } => {
                    self.macros.insert(name.clone(), ());
                }
                ASTNode::Import { module: _, functions } => {
                    for (fname, arity) in functions {
                        let key = format!("{}/{}", fname, arity);
                        self.functions.entry(key).or_insert(FunctionInfo {
                            arity: *arity,
                            defined: false,
                            line: 0,
                        });
                    }
                }
                _ => {}
            }
        }
    }

    fn parse_export_item(item: &ASTNode) -> Option<String> {
        match item {
            ASTNode::Id(s) | ASTNode::Const(s) => {
                if let Some((name, arity_str)) = s.split_once('/') {
                    if let Ok(arity) = arity_str.parse::<usize>() {
                        return Some(format!("{}/{}", name, arity));
                    }
                }
                None
            }
            ASTNode::BinOp { op, left, right } if op == "/" => {
                if let (ASTNode::Id(name), ASTNode::Const(arity_str)) = (left.as_ref(), right.as_ref()) {
                    if let Ok(arity) = arity_str.parse::<usize>() {
                        return Some(format!("{}/{}", name, arity));
                    }
                }
                None
            }
            _ => None,
        }
    }

    fn analyze_node(&mut self, node: &ASTNode) {
        match node {
            ASTNode::Attribute { name, args } if name == "module" => {
                if let Some(first) = args.first() {
                    match first {
                        ASTNode::Id(m) | ASTNode::Const(m) | ASTNode::StringLit(m) => {
                            self.module_name = Some(m.trim_matches('\'').to_string());
                        }
                        _ => {}
                    }
                }
            }
            ASTNode::Attribute { name, args } if name == "export" => {
                if let Some(ASTNode::List(items)) = args.first() {
                    for item in items {
                        if let Some(key) = Self::parse_export_item(item) {
                            self.exported.insert(key);
                        }
                    }
                }
            }
            ASTNode::Call { module, func, args } => {
                for arg in args {
                    self.analyze_node(arg);
                }
                // Этап 2: проверяем только локальные вызовы без module:func.
                if module.is_none() {
                    let key = format!("{}/{}", func, args.len());
                    if !self.functions.contains_key(&key) {
                        self.error(&format!("Вызов неопределённой функции {}", key), 0);
                    }
                }
            }
            ASTNode::FunctionDef { args, body, .. } => {
                self.push_scope();
                for arg in args {
                    self.bind_var(arg, 0);
                }
                for expr in body {
                    self.analyze_node(expr);
                }
                self.pop_scope();
            }
            ASTNode::Assignment { id, expr } => {
                // RHS анализируется до связывания LHS.
                self.analyze_node(expr);
                self.bind_var(id, 0);
            }
            ASTNode::Id(name) => {
                if Self::is_erlang_variable_name(name) && name != "_" && !self.is_var_bound(name) {
                    self.warning(
                        &format!("Переменная '{}' используется до привязки", name),
                        0,
                    );
                }
            }
            ASTNode::MacroVar(name) => {
                if !self.macros.contains_key(name) {
                    self.error(
                        &format!("Макрос ?{} не определён (-define отсутствует)", name),
                        0,
                    );
                }
            }
            ASTNode::BinOp { left, right, .. } | ASTNode::Condition { left, right, .. } => {
                self.analyze_node(left);
                self.analyze_node(right);
            }
            ASTNode::Case { expr, clauses } => {
                self.analyze_node(expr);
                for (pat, body) in clauses {
                    self.push_scope();
                    self.bind_pattern(pat);
                    self.analyze_node(body);
                    self.pop_scope();
                }
            }
            ASTNode::Fun { args, body } => {
                self.push_scope();
                for arg in args {
                    self.bind_var(arg, 0);
                }
                self.analyze_node(body);
                self.pop_scope();
            }
            ASTNode::List(items) | ASTNode::Tuple(items) | ASTNode::Seq(items) => {
                for item in items {
                    self.analyze_node(item);
                }
            }
            ASTNode::Map(pairs) => {
                for (k, v) in pairs {
                    self.analyze_node(k);
                    self.analyze_node(v);
                }
            }
            ASTNode::Define { value, .. } => self.analyze_node(value),
            _ => {}
        }
    }

    fn analyze_all(&mut self, nodes: &[ASTNode]) {
        self.collect_definitions(nodes);

        for node in nodes {
            self.analyze_node(node);
        }

        for key in self.exported.clone() {
            if !self.functions.get(&key).map_or(false, |f| f.defined) {
                self.error(&format!("Экспортируется неопределённая функция {}", key), 0);
            }
        }
    }

    fn print_results(&self) {
        if self.errors.is_empty() && self.warnings.is_empty() {
            println!("\nСЕМАНТИЧЕСКИХ ОШИБОК И ПРЕДУПРЕЖДЕНИЙ НЕ ОБНАРУЖЕНО");
            return;
        }

        if !self.errors.is_empty() {
            println!("\nСЕМАНТИЧЕСКИЕ ОШИБКИ ({}):", self.errors.len());
            // println!("{}", "=".repeat(60));
            for e in &self.errors {
                println!("  СЕМАНТИЧЕСКАЯ ОШИБКА [{}]: {}", e.line, e.message);
            }
            // println!("{}", "=".repeat(60));
        }

        if !self.warnings.is_empty() {
            println!("\nПРЕДУПРЕЖДЕНИЯ ({}):", self.warnings.len());
            // println!("{}", "=".repeat(60));
            for w in &self.warnings {
                println!("  ПРЕДУПРЕЖДЕНИЕ [{}]: {}", w.line, w.message);
            }
            // println!("{}", "=".repeat(60));
        }
    }
}

// ==================== СИСТЕМА ЗНАЧЕНИЙ ИНТЕРПРЕТАТОРА (ШАГ 1) ====================

#[derive(Debug, Clone)]
enum Value {
    Int(i64),
    Float(f64),
    Bool(bool),
    String(String),
    Atom(String),
    List(Vec<Value>),
    Tuple(Vec<Value>),
    Map(Vec<(Value, Value)>),
    Fun { args: Vec<String>, body: Box<ASTNode>, env: HashMap<String, Value> },
}

impl fmt::Display for Value {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        match self {
            Value::Int(i) => write!(f, "{}", i),
            Value::Float(fl) => {
                let s = format!("{}", fl);
                if s.contains('.') || s.contains('e') || s.contains('E') {
                    write!(f, "{}", s)
                } else {
                    write!(f, "{}.0", s)
                }
            }
            Value::Bool(b) => write!(f, "{}", b),
            Value::String(s) => write!(f, "\"{}\"", s),
            Value::Atom(a) => write!(f, "{}", a),
            Value::List(items) => {
                write!(f, "[")?;
                for (i, item) in items.iter().enumerate() {
                    if i > 0 { write!(f, ", ")?; }
                    write!(f, "{}", item)?;
                }
                write!(f, "]")
            }
            Value::Tuple(items) => {
                write!(f, "{{")?;
                for (i, item) in items.iter().enumerate() {
                    if i > 0 { write!(f, ", ")?; }
                    write!(f, "{}", item)?;
                }
                write!(f, "}}")
            }
            Value::Map(pairs) => {
                write!(f, "#{{")?;
                for (i, (k, v)) in pairs.iter().enumerate() {
                    if i > 0 { write!(f, ", ")?; }
                    write!(f, "{} => {}", k, v)?;
                }
                write!(f, "}}")
            }
            Value::Fun { .. } => write!(f, "#Fun<anonymous>"),
        }
    }
}

impl PartialEq for Value {
    fn eq(&self, other: &Self) -> bool {
        match (self, other) {
            (Value::Int(a), Value::Int(b)) => a == b,
            (Value::Float(a), Value::Float(b)) => (a - b).abs() < f64::EPSILON,
            (Value::Int(a), Value::Float(b)) => (*a as f64 - *b).abs() < f64::EPSILON,
            (Value::Float(a), Value::Int(b)) => (*a - *b as f64).abs() < f64::EPSILON,
            (Value::Bool(a), Value::Bool(b)) => a == b,
            (Value::String(a), Value::String(b)) => a == b,
            (Value::Atom(a), Value::Atom(b)) => a == b,
            (Value::List(a), Value::List(b)) => a == b,
            (Value::Tuple(a), Value::Tuple(b)) => a == b,
            (Value::Map(a), Value::Map(b)) => {
                if a.len() != b.len() { return false; }
                a.iter().all(|(ka, va)| {
                    b.iter().any(|(kb, vb)| ka == kb && va == vb)
                })
            }
            _ => false,
        }
    }
}

// ==================== СТРУКТУРА ИНТЕРПРЕТАТОРА (ШАГ 2) ====================

#[derive(Debug, Clone)]
struct ErlangFunc {
    args: Vec<String>,
    body: Vec<ASTNode>,
}

struct Interpreter {
    scopes: Vec<HashMap<String, Value>>,
    functions: HashMap<String, ErlangFunc>,
    macros: HashMap<String, Value>,
    output: Vec<String>,
    call_depth: usize,
}

impl Interpreter {
    fn new() -> Self {
        Interpreter {
            scopes: Vec::new(),
            functions: HashMap::new(),
            macros: HashMap::new(),
            output: Vec::new(),
            call_depth: 0,
        }
    }

    fn push_scope(&mut self) {
        self.scopes.push(HashMap::new());
    }

    fn pop_scope(&mut self) {
        self.scopes.pop();
    }

    fn eval_const(&self, node: &ASTNode) -> Result<Value, String> {
        match node {
            ASTNode::Const(s) => {
                if let Ok(i) = s.parse::<i64>() {
                    Ok(Value::Int(i))
                } else if let Ok(f) = s.parse::<f64>() {
                    Ok(Value::Float(f))
                } else {
                    Ok(Value::Atom(s.to_lowercase()))
                }
            }
            ASTNode::StringLit(s) => Ok(Value::String(s.clone())),
            ASTNode::Id(name) => Ok(Value::Atom(name.to_lowercase())),
            ASTNode::List(items) => {
                let mut vals = Vec::new();
                for item in items {
                    vals.push(self.eval_const(item)?);
                }
                Ok(Value::List(vals))
            }
            ASTNode::Tuple(items) => {
                let mut vals = Vec::new();
                for item in items {
                    vals.push(self.eval_const(item)?);
                }
                Ok(Value::Tuple(vals))
            }
            _ => Err(format!("Невозможно вычислить константу: {:?}", node)),
        }
    }

    fn collect_definitions(&mut self, nodes: &[ASTNode]) {
        for node in nodes {
            match node {
                ASTNode::FunctionDef { name, args, body } => {
                    let key = format!("{}/{}", name, args.len());
                    self.functions.insert(key, ErlangFunc {
                        args: args.clone(),
                        body: body.clone(),
                    });
                }
                ASTNode::Define { name, value } => {
                    if let Ok(val) = self.eval_const(value) {
                        self.macros.insert(name.clone(), val);
                    }
                }
                _ => {}
            }
        }
    }

    fn capture_env(&self) -> HashMap<String, Value> {
        let mut env = HashMap::new();
        for scope in &self.scopes {
            for (k, v) in scope {
                env.insert(k.clone(), v.clone());
            }
        }
        env
    }

    fn eval_binop_float(&self, op: &str, a: f64, b: f64) -> Result<Value, String> {
        match op {
            "+" => Ok(Value::Float(a + b)),
            "-" => Ok(Value::Float(a - b)),
            "*" => Ok(Value::Float(a * b)),
            "/" => {
                if b == 0.0 {
                    Err("Деление на ноль".to_string())
                } else {
                    Ok(Value::Float(a / b))
                }
            }
            _ => Err(format!("Неизвестный оператор: {}", op)),
        }
    }

    fn match_pattern(&self, pat: &ASTNode, val: &Value, scope: &mut HashMap<String, Value>) -> bool {
        match (pat, val) {
            (ASTNode::Const(c), Value::Atom(a)) if c == &a.to_uppercase() => true,
            (ASTNode::Const(c), Value::Int(i)) if c == &i.to_string() => true,
            (ASTNode::Const(c), Value::Float(f)) => {
                c.parse::<f64>().ok().map_or(false, |cf| (cf - f).abs() < f64::EPSILON)
            }
            (ASTNode::Id(name), _) if name != "_" && name.chars().next().map_or(false, |c| c.is_uppercase()) => {
                scope.insert(name.clone(), val.clone());
                true
            }
            (ASTNode::Id(name), _) if name == "_" => true,
            (ASTNode::Id(name), Value::Atom(a)) if name == a => true,
            (ASTNode::List(pats), Value::List(items)) if pats.len() == items.len() => {
                pats.iter().zip(items.iter()).all(|(p, v)| self.match_pattern(p, v, scope))
            }
            (ASTNode::Tuple(pats), Value::Tuple(items)) if pats.len() == items.len() => {
                pats.iter().zip(items.iter()).all(|(p, v)| self.match_pattern(p, v, scope))
            }
            _ => false,
        }
    }

    fn eval_bif(&mut self, module: &str, func: &str, args: &[Value]) -> Result<Value, String> {
        match (module, func, args) {
            ("io", "format", [Value::String(fmt)]) => {
                let result = fmt.replace("~n", "\n").replace("~~", "~");
                self.output.push(result);
                Ok(Value::Atom("ok".to_string()))
            }
            ("io", "format", [Value::String(fmt), Value::List(vals)]) => {
                let mut result = String::new();
                let mut rest = fmt.as_str();
                let mut val_iter = vals.iter();
                while let Some(pos) = rest.find('~') {
                    result.push_str(&rest[..pos]);
                    rest = &rest[pos + 1..];
                    if rest.is_empty() {
                        result.push('~');
                        break;
                    }
                    let (ch, next) = rest.split_at(1);
                    rest = next;
                    match ch {
                        "p" => {
                            if let Some(v) = val_iter.next() {
                                result.push_str(&format!("{}", v));
                            }
                        }
                        "s" => {
                            if let Some(Value::String(s)) = val_iter.next() {
                                result.push_str(s);
                            } else if let Some(v) = val_iter.next() {
                                result.push_str(&format!("{}", v));
                            }
                        }
                        "n" => result.push('\n'),
                        "~" => result.push('~'),
                        c => {
                            result.push('~');
                            result.push_str(c);
                        }
                    }
                }
                result.push_str(rest);
                self.output.push(result);
                Ok(Value::Atom("ok".to_string()))
            }
            ("lists", "foreach", [Value::Fun { args: fargs, body, env }, Value::List(items)]) => {
                for item in items {
                    self.push_scope();
                    let scope = self.scopes.last_mut().unwrap();
                    for (k, v) in env {
                        scope.insert(k.clone(), v.clone());
                    }
                    if let Some(arg_name) = fargs.first() {
                        scope.insert(arg_name.clone(), item.clone());
                    }
                    self.eval(body)?;
                    self.pop_scope();
                }
                Ok(Value::Atom("ok".to_string()))
            }
            ("lists", "map", [Value::Fun { args: fargs, body, env }, Value::List(items)]) => {
                let mut results = Vec::new();
                for item in items {
                    self.push_scope();
                    let scope = self.scopes.last_mut().unwrap();
                    for (k, v) in env {
                        scope.insert(k.clone(), v.clone());
                    }
                    if let Some(arg_name) = fargs.first() {
                        scope.insert(arg_name.clone(), item.clone());
                    }
                    results.push(self.eval(body)?);
                    self.pop_scope();
                }
                Ok(Value::List(results))
            }
            ("maps", "map", [Value::Fun { args: fargs, body, env }, Value::Map(pairs)]) => {
                let mut results = Vec::new();
                for (k, v) in pairs {
                    self.push_scope();
                    let scope = self.scopes.last_mut().unwrap();
                    for (nk, nv) in env {
                        scope.insert(nk.clone(), nv.clone());
                    }
                    if fargs.len() >= 1 {
                        scope.insert(fargs[0].clone(), k.clone());
                    }
                    if fargs.len() >= 2 {
                        scope.insert(fargs[1].clone(), v.clone());
                    }
                    let new_val = self.eval(body)?;
                    results.push((k.clone(), new_val));
                    self.pop_scope();
                }
                Ok(Value::Map(results))
            }
            _ => Err(format!("BIF {}/{} не реализован (аргументов: {})", module, func, args.len())),
        }
    }

    fn eval_body(&mut self, body: &[ASTNode]) -> Result<Value, String> {
        let mut result = Ok(Value::Atom("ok".to_string()));
        for node in body {
            result = self.eval(node);
        }
        result
    }

    fn eval(&mut self, node: &ASTNode) -> Result<Value, String> {
        match node {
            ASTNode::Const(s) => {
                if let Ok(i) = s.parse::<i64>() {
                    Ok(Value::Int(i))
                } else if let Ok(f) = s.parse::<f64>() {
                    Ok(Value::Float(f))
                } else {
                    Ok(Value::Atom(s.to_lowercase()))
                }
            }
            ASTNode::StringLit(s) => Ok(Value::String(s.clone())),
            ASTNode::Id(name) => {
                if name == "_" || name.chars().next().map_or(false, |c| c.is_uppercase()) {
                    for scope in self.scopes.iter().rev() {
                        if let Some(val) = scope.get(name) {
                            return Ok(val.clone());
                        }
                    }
                    Err(format!("Переменная {} не определена", name))
                } else {
                    Ok(Value::Atom(name.clone()))
                }
            }
            ASTNode::BinOp { op, left, right } => {
                let l = self.eval(left)?;
                let r = self.eval(right)?;
                match (l, r) {
                    (Value::Int(a), Value::Int(b)) => {
                        match op.as_str() {
                            "+" => Ok(Value::Int(a + b)),
                            "-" => Ok(Value::Int(a - b)),
                            "*" => Ok(Value::Int(a * b)),
                            "/" => {
                                if b == 0 {
                                    Err("Деление на ноль".to_string())
                                } else {
                                    Ok(Value::Int(a / b))
                                }
                            }
                            _ => Err(format!("Неизвестный оператор: {}", op)),
                        }
                    }
                    (Value::Int(a), Value::Float(b)) => self.eval_binop_float(op, a as f64, b),
                    (Value::Float(a), Value::Int(b)) => self.eval_binop_float(op, a, b as f64),
                    (Value::Float(a), Value::Float(b)) => self.eval_binop_float(op, a, b),
                    _ => Err("BinOp: нечисловые операнды".to_string()),
                }
            }
            ASTNode::Condition { op, left, right } => {
                let l = self.eval(left)?;
                let r = self.eval(right)?;
                match op.as_str() {
                    ">" => Ok(Value::Bool(gt(&l, &r)?)),
                    "<" => Ok(Value::Bool(lt(&l, &r)?)),
                    ">=" => Ok(Value::Bool(ge(&l, &r)?)),
                    "<=" => Ok(Value::Bool(le(&l, &r)?)),
                    "=" => Ok(Value::Bool(l == r)),
                    "!" => Ok(Value::Bool(l != r)),
                    _ => Err(format!("Неизвестный оператор сравнения: {}", op)),
                }
            }
            ASTNode::Assignment { id, expr } => {
                let val = self.eval(expr)?;
                if let Some(scope) = self.scopes.last_mut() {
                    scope.insert(id.clone(), val.clone());
                } else {
                    self.scopes.push(HashMap::new());
                    self.scopes[0].insert(id.clone(), val.clone());
                }
                Ok(val)
            }
            ASTNode::List(items) => {
                let mut vals = Vec::new();
                for item in items {
                    vals.push(self.eval(item)?);
                }
                Ok(Value::List(vals))
            }
            ASTNode::Tuple(items) => {
                let mut vals = Vec::new();
                for item in items {
                    vals.push(self.eval(item)?);
                }
                Ok(Value::Tuple(vals))
            }
            ASTNode::Map(pairs) => {
                let mut vals = Vec::new();
                for (k, v) in pairs {
                    let k_val = self.eval(k)?;
                    let v_val = self.eval(v)?;
                    vals.push((k_val, v_val));
                }
                Ok(Value::Map(vals))
            }
            ASTNode::MacroVar(name) => {
                self.macros.get(name).cloned()
                    .ok_or_else(|| format!("Макрос ?{} не определён", name))
            }
            ASTNode::Fun { args, body } => {
                let env = self.capture_env();
                Ok(Value::Fun {
                    args: args.clone(),
                    body: body.clone(),
                    env,
                })
            }
            ASTNode::Call { module, func, args } => {
                let mut evaluated_args = Vec::new();
                for arg in args {
                    evaluated_args.push(self.eval(arg)?);
                }

                if let Some(mod_name) = module {
                    return self.eval_bif(mod_name, func, &evaluated_args);
                }

                let key = format!("{}/{}", func, args.len());
                if let Some(erlang_func) = self.functions.get(&key).cloned() {
                    self.call_depth += 1;
                    if self.call_depth > 100 {
                        self.call_depth -= 1;
                        return Err("Превышена максимальная глубина рекурсии".to_string());
                    }
                    self.push_scope();
                    for (arg_name, arg_val) in erlang_func.args.iter().zip(evaluated_args) {
                        if let Some(scope) = self.scopes.last_mut() {
                            scope.insert(arg_name.clone(), arg_val);
                        }
                    }
                    let result = self.eval_body(&erlang_func.body);
                    self.pop_scope();
                    self.call_depth -= 1;
                    result
                } else {
                    Err(format!("Функция {} не определена", key))
                }
            }
            ASTNode::Case { expr, clauses } => {
                let val = self.eval(expr)?;
                for (pat, body) in clauses {
                    let mut scope = HashMap::new();
                    if self.match_pattern(pat, &val, &mut scope) {
                        self.push_scope();
                        if let Some(s) = self.scopes.last_mut() {
                            for (k, v) in scope {
                                s.insert(k, v);
                            }
                        }
                        let result = self.eval(body);
                        self.pop_scope();
                        return result;
                    }
                }
                Err(format!("Нет подходящего clause для значения {}", val))
            }
            ASTNode::Seq(items) => {
                let mut result = Ok(Value::Atom("ok".to_string()));
                for item in items {
                    result = self.eval(item);
                }
                result
            }
            ASTNode::FunctionDef { .. }
            | ASTNode::Define { .. }
            | ASTNode::Error
            | ASTNode::Attribute { .. }
            | ASTNode::Export(_)
            | ASTNode::Import { .. } => Ok(Value::Atom("ok".to_string())),
        }
    }

    fn run(&mut self) -> Result<Value, String> {
        if let Some(func) = self.functions.get("main/0").cloned() {
            self.push_scope();
            let result = self.eval_body(&func.body);
            self.pop_scope();
            result
        } else {
            Err("main/0 не найдена".to_string())
        }
    }

    fn run_all(&mut self, nodes: &[ASTNode]) -> Result<Value, String> {
        self.collect_definitions(nodes);
        self.run()
    }
}

fn gt(a: &Value, b: &Value) -> Result<bool, String> {
    match (a, b) {
        (Value::Int(x), Value::Int(y)) => Ok(x > y),
        (Value::Int(x), Value::Float(y)) => Ok((*x as f64) > *y),
        (Value::Float(x), Value::Int(y)) => Ok(*x > (*y as f64)),
        (Value::Float(x), Value::Float(y)) => Ok(x > y),
        _ => Err("Сравнение > применимо только к числам".to_string()),
    }
}

fn lt(a: &Value, b: &Value) -> Result<bool, String> {
    match (a, b) {
        (Value::Int(x), Value::Int(y)) => Ok(x < y),
        (Value::Int(x), Value::Float(y)) => Ok((*x as f64) < *y),
        (Value::Float(x), Value::Int(y)) => Ok(*x < (*y as f64)),
        (Value::Float(x), Value::Float(y)) => Ok(x < y),
        _ => Err("Сравнение < применимо только к числам".to_string()),
    }
}

fn ge(a: &Value, b: &Value) -> Result<bool, String> {
    match (a, b) {
        (Value::Int(x), Value::Int(y)) => Ok(x >= y),
        (Value::Int(x), Value::Float(y)) => Ok((*x as f64) >= *y),
        (Value::Float(x), Value::Int(y)) => Ok(*x >= (*y as f64)),
        (Value::Float(x), Value::Float(y)) => Ok(x >= y),
        _ => Err("Сравнение >= применимо только к числам".to_string()),
    }
}

fn le(a: &Value, b: &Value) -> Result<bool, String> {
    match (a, b) {
        (Value::Int(x), Value::Int(y)) => Ok(x <= y),
        (Value::Int(x), Value::Float(y)) => Ok((*x as f64) <= *y),
        (Value::Float(x), Value::Int(y)) => Ok(*x <= (*y as f64)),
        (Value::Float(x), Value::Float(y)) => Ok(x <= y),
        _ => Err("Сравнение <= применимо только к числам".to_string()),
    }
}

// ==================== ТЕСТЫ ====================

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn test_lexer_basic_tokens() {
        let mut lexer = Lexer::new("module test.\n".to_string());
        let _tokens = lexer.tokenize();
        assert_eq!(_tokens.len(), 4);
        assert_eq!(_tokens[0].token_type, TokenType::Keyword);
        assert_eq!(_tokens[0].lexeme, "module");
        assert_eq!(_tokens[1].token_type, TokenType::Id);
        assert_eq!(_tokens[1].lexeme, "test");
        assert_eq!(_tokens[2].token_type, TokenType::Dot);
    }

    #[test]
    fn test_lexer_string_literal() {
        let mut lexer = Lexer::new("\"Hello, World!\"".to_string());
        let tokens = lexer.tokenize();
        assert_eq!(tokens[0].token_type, TokenType::ConstString);
    }

    #[test]
    fn test_lexer_numbers() {
        let mut lexer = Lexer::new("123 45.67 0xFF".to_string());
        let tokens = lexer.tokenize();
        assert_eq!(tokens[0].token_type, TokenType::ConstInt);
        assert_eq!(tokens[1].token_type, TokenType::ConstFloat);
        assert_eq!(tokens[2].token_type, TokenType::ConstInt);
    }

    #[test]
    fn test_lexer_operators() {
        let mut lexer = Lexer::new("= + - * / -> =>".to_string());
        let tokens = lexer.tokenize();
        assert_eq!(tokens[0].token_type, TokenType::Assign);
        assert_eq!(tokens[1].token_type, TokenType::Plus);
        assert_eq!(tokens[2].token_type, TokenType::Minus);
        assert_eq!(tokens[3].token_type, TokenType::Mul);
        assert_eq!(tokens[4].token_type, TokenType::Div);
        assert_eq!(tokens[5].token_type, TokenType::Arrow);
        assert_eq!(tokens[5].value, "->");
        assert_eq!(tokens[6].token_type, TokenType::Arrow);
        assert_eq!(tokens[6].value, "=>");
    }

    #[test]
    fn test_parser_arithmetic() {
        let mut lexer = Lexer::new("X = 1 + 2 * 3".to_string());
        let tokens = lexer.tokenize();
        let mut parser = Parser::new(tokens);
        let nodes = parser.parse_all();
        assert!(!nodes.is_empty());
        match &nodes[0] {
            ASTNode::Assignment { id, expr } => {
                assert_eq!(id, "X");
                match &**expr {
                    ASTNode::BinOp { op, left: _, right: _ } => {
                        assert_eq!(op, "+");
                    }
                    _ => panic!("Expected BinOp"),
                }
            }
            _ => panic!("Expected Assignment"),
        }
    }

    #[test]
    fn test_parser_list() {
        let mut lexer = Lexer::new("List = [1, 2, 3]".to_string());
        let tokens = lexer.tokenize();
        let mut parser = Parser::new(tokens);
        let nodes = parser.parse_all();
        assert!(!nodes.is_empty());
        match &nodes[0] {
            ASTNode::Assignment { id, expr } => {
                assert_eq!(id, "List");
                match &**expr {
                    ASTNode::List(items) => {
                        assert_eq!(items.len(), 3);
                    }
                    _ => panic!("Expected List"),
                }
            }
            _ => panic!("Expected Assignment"),
        }
    }

    #[test]
    fn test_parser_map() {
        let mut lexer = Lexer::new("Map = #{name => \"Alice\", age => 30}".to_string());
        let tokens = lexer.tokenize();
        let mut parser = Parser::new(tokens);
        let nodes = parser.parse_all();
        assert!(!nodes.is_empty());
        match &nodes[0] {
            ASTNode::Assignment { id, expr } => {
                assert_eq!(id, "Map");
                match &**expr {
                    ASTNode::Map(pairs) => {
                        assert_eq!(pairs.len(), 2);
                    }
                    _ => panic!("Expected Map"),
                }
            }
            _ => panic!("Expected Assignment"),
        }
    }

    #[test]
    fn test_parser_function_call() {
        let mut lexer = Lexer::new("io:format(\"Hello\")".to_string());
        let tokens = lexer.tokenize();
        let mut parser = Parser::new(tokens);
        let nodes = parser.parse_all();
        assert!(!nodes.is_empty());
        match &nodes[0] {
            ASTNode::Call { module, func, args } => {
                assert_eq!(module.as_ref().unwrap(), "io");
                assert_eq!(func, "format");
                assert_eq!(args.len(), 1);
            }
            _ => panic!("Expected Call"),
        }
    }

    /// #invalid вне контекста map → парсер даёт ASTNode::Error (лексер # считает Hash-токеном)
    #[test]
    fn test_parser_bare_hash_is_error() {
        let mut lexer = Lexer::new("#invalid".to_string());
        let tokens = lexer.tokenize();
        let mut parser = Parser::new(tokens);
        let nodes = parser.parse_all();
        assert!(!nodes.is_empty());
        assert!(matches!(nodes[0], ASTNode::Error), "ожидался ASTNode::Error для #invalid");
        assert!(!parser.errors.is_empty(), "парсер должен зафиксировать ошибку");
    }

    #[test]
    fn test_parser_case() {
        let mut lexer = Lexer::new("case X of 1 -> ok; 2 -> error end".to_string());
        let tokens = lexer.tokenize();
        let mut parser = Parser::new(tokens);
        let nodes = parser.parse_all();
        assert!(!nodes.is_empty());
        match &nodes[0] {
            ASTNode::Case { expr: _, clauses } => {
                assert_eq!(clauses.len(), 2);
            }
            _ => panic!("Expected Case"),
        }
    }

    #[test]
    fn test_parser_function_definition() {
        let mut lexer = Lexer::new("add(X, Y) -> X + Y.".to_string());
        let tokens = lexer.tokenize();
        let mut parser = Parser::new(tokens);
        let nodes = parser.parse_all();
        assert!(!nodes.is_empty());
        match &nodes[0] {
            ASTNode::FunctionDef { name, args, body } => {
                assert_eq!(name, "add");
                assert_eq!(args.len(), 2);
                assert_eq!(body.len(), 1);
            }
            _ => panic!("Expected FunctionDef"),
        }
    }

    // ── 10 новых тестов парсера ──────────────────────────────────────────────

    /// X = [] → Assignment { expr: List([]) }
    #[test]
    fn test_parser_empty_list() {
        let mut lexer = Lexer::new("X = []".to_string());
        let tokens = lexer.tokenize();
        let mut parser = Parser::new(tokens);
        let nodes = parser.parse_all();
        assert!(!nodes.is_empty(), "должен разобрать хотя бы один узел");
        match &nodes[0] {
            ASTNode::Assignment { id, expr } => {
                assert_eq!(id, "X");
                match expr.as_ref() {
                    ASTNode::List(items) => assert_eq!(items.len(), 0),
                    _ => panic!("ожидался List"),
                }
            }
            _ => panic!("ожидался Assignment"),
        }
    }

    /// T = {1, 2, 3} → Assignment { expr: Tuple(3 элемента) }
    #[test]
    fn test_parser_tuple() {
        let mut lexer = Lexer::new("T = {1, 2, 3}".to_string());
        let tokens = lexer.tokenize();
        let mut parser = Parser::new(tokens);
        let nodes = parser.parse_all();
        assert!(!nodes.is_empty());
        match &nodes[0] {
            ASTNode::Assignment { id, expr } => {
                assert_eq!(id, "T");
                match expr.as_ref() {
                    ASTNode::Tuple(items) => assert_eq!(items.len(), 3),
                    _ => panic!("ожидался Tuple"),
                }
            }
            _ => panic!("ожидался Assignment"),
        }
    }

    /// -module(foo). → Attribute { name: "module" }
    #[test]
    fn test_parser_module_attribute() {
        let mut lexer = Lexer::new("-module(foo).".to_string());
        let tokens = lexer.tokenize();
        let mut parser = Parser::new(tokens);
        let nodes = parser.parse_all();
        assert!(!nodes.is_empty());
        match &nodes[0] {
            ASTNode::Attribute { name, args } => {
                assert_eq!(name, "module");
                assert_eq!(args.len(), 1);
            }
            _ => panic!("ожидался Attribute"),
        }
    }

    /// -define(PI, 3.14). → Define { name: "PI", value: Const("3.14") }
    #[test]
    fn test_parser_define() {
        let mut lexer = Lexer::new("-define(PI, 3.14).".to_string());
        let tokens = lexer.tokenize();
        let mut parser = Parser::new(tokens);
        let nodes = parser.parse_all();
        assert!(!nodes.is_empty());
        match &nodes[0] {
            ASTNode::Define { name, value } => {
                assert_eq!(name, "PI");
                match value.as_ref() {
                    ASTNode::Const(v) => assert_eq!(v, "3.14"),
                    _ => panic!("ожидался Const"),
                }
            }
            _ => panic!("ожидался Define"),
        }
    }

    /// X = (1 + 2) * 3 → умножение является корневым оператором (приоритет)
    #[test]
    fn test_parser_nested_arith_precedence() {
        let mut lexer = Lexer::new("X = (1 + 2) * 3".to_string());
        let tokens = lexer.tokenize();
        let mut parser = Parser::new(tokens);
        let nodes = parser.parse_all();
        assert!(!nodes.is_empty());
        match &nodes[0] {
            ASTNode::Assignment { id, expr } => {
                assert_eq!(id, "X");
                match expr.as_ref() {
                    ASTNode::BinOp { op, .. } => assert_eq!(op, "*"),
                    _ => panic!("ожидался BinOp *"),
                }
            }
            _ => panic!("ожидался Assignment"),
        }
    }

    /// X = ?PI → Assignment { expr: MacroVar("PI") }
    #[test]
    fn test_parser_macro_var() {
        let mut lexer = Lexer::new("X = ?PI".to_string());
        let tokens = lexer.tokenize();
        let mut parser = Parser::new(tokens);
        let nodes = parser.parse_all();
        assert!(!nodes.is_empty());
        match &nodes[0] {
            ASTNode::Assignment { id, expr } => {
                assert_eq!(id, "X");
                match expr.as_ref() {
                    ASTNode::MacroVar(name) => assert_eq!(name, "PI"),
                    _ => panic!("ожидался MacroVar"),
                }
            }
            _ => panic!("ожидался Assignment"),
        }
    }

    /// R = A > B → Assignment { expr: Condition { op: ">" } }
    #[test]
    fn test_parser_comparison_expr() {
        let mut lexer = Lexer::new("R = A > B".to_string());
        let tokens = lexer.tokenize();
        let mut parser = Parser::new(tokens);
        let nodes = parser.parse_all();
        assert!(!nodes.is_empty());
        match &nodes[0] {
            ASTNode::Assignment { id, expr } => {
                assert_eq!(id, "R");
                match expr.as_ref() {
                    ASTNode::Condition { op, .. } => assert_eq!(op, ">"),
                    _ => panic!("ожидался Condition"),
                }
            }
            _ => panic!("ожидался Assignment"),
        }
    }

    /// F = fun(X) -> X + 1 end → Assignment { expr: Fun { args: ["X"] } }
    #[test]
    fn test_parser_fun_expr() {
        let mut lexer = Lexer::new("F = fun(X) -> X + 1 end".to_string());
        let tokens = lexer.tokenize();
        let mut parser = Parser::new(tokens);
        let nodes = parser.parse_all();
        assert!(!nodes.is_empty());
        match &nodes[0] {
            ASTNode::Assignment { id, expr } => {
                assert_eq!(id, "F");
                match expr.as_ref() {
                    ASTNode::Fun { args, .. } => assert_eq!(args, &vec!["X".to_string()]),
                    _ => panic!("ожидался Fun"),
                }
            }
            _ => panic!("ожидался Assignment"),
        }
    }

    /// -export([main/0]). → Attribute { name: "export", args: [List([_])] }
    #[test]
    fn test_parser_export_attribute() {
        let mut lexer = Lexer::new("-export([main/0]).".to_string());
        let tokens = lexer.tokenize();
        let mut parser = Parser::new(tokens);
        let nodes = parser.parse_all();
        assert!(!nodes.is_empty());
        match &nodes[0] {
            ASTNode::Attribute { name, args } => {
                assert_eq!(name, "export");
                assert!(!args.is_empty());
                match &args[0] {
                    ASTNode::List(items) => assert_eq!(items.len(), 1),
                    _ => panic!("ожидался List внутри export"),
                }
            }
            _ => panic!("ожидался Attribute"),
        }
    }

    /// map-pair = binary-expr Arrow expr, где Arrow = "=>"
    /// Грамматика: map-pair = binary-expr "=>" expr
    /// Входная строка:  #{a + 1 => ok}
    ///   ключ   — binary-expr: a + 1 → BinOp { op: "+", left: Id("a"), right: Const("1") }
    ///   стрелка — "=>" (Arrow)
    ///   значение — expr: ok → Id("ok")
    #[test]
    fn test_parser_map_pair_binary_expr_key() {
        let mut lexer = Lexer::new("#{a + 1 => ok}".to_string());
        let tokens = lexer.tokenize();
        let mut parser = Parser::new(tokens);
        let nodes = parser.parse_all();

        assert!(!nodes.is_empty(), "должен разобрать хотя бы один узел");
        match &nodes[0] {
            ASTNode::Map(pairs) => {
                assert_eq!(pairs.len(), 1, "ожидалась ровно одна пара в map");
                let (key, val) = &pairs[0];
                // ключ — binary-expr: a + 1
                match key {
                    ASTNode::BinOp { op, left, right } => {
                        assert_eq!(op, "+", "оператор ключа должен быть '+'");
                        assert!(matches!(left.as_ref(), ASTNode::Id(n) if n == "a"));
                        assert!(matches!(right.as_ref(), ASTNode::Const(v) if v == "1"));
                    }
                    _ => panic!("ключ map-pair должен быть BinOp, получен {:?}", key),
                }
                // значение — expr: ok
                assert!(matches!(val, ASTNode::Id(n) if n == "ok"), "значение map-pair должно быть Id(ok)");
            }
            _ => panic!("ожидался ASTNode::Map, получен {:?}", nodes[0]),
        }
        assert!(parser.errors.is_empty(), "синтаксических ошибок быть не должно: {:?}", parser.errors);
    }

    /// foo() -> 1. bar() -> 2. → 2 узла FunctionDef
    #[test]
    fn test_parser_multiple_function_defs() {
        let mut lexer = Lexer::new("foo() -> 1. bar() -> 2.".to_string());
        let tokens = lexer.tokenize();
        let mut parser = Parser::new(tokens);
        let nodes = parser.parse_all();
        assert_eq!(nodes.len(), 2, "должно быть ровно 2 определения функции");
        match &nodes[0] {
            ASTNode::FunctionDef { name, .. } => assert_eq!(name, "foo"),
            _ => panic!("ожидался FunctionDef foo"),
        }
        match &nodes[1] {
            ASTNode::FunctionDef { name, .. } => assert_eq!(name, "bar"),
            _ => panic!("ожидался FunctionDef bar"),
        }
    }

    #[test]
    fn test_semantic_stage1_collect_definitions_ok() {
        let nodes = vec![
            ASTNode::Define {
                name: "PI".to_string(),
                value: Box::new(ASTNode::Const("3.14".to_string())),
            },
            ASTNode::Import {
                module: "lists".to_string(),
                functions: vec![("map".to_string(), 2)],
            },
            ASTNode::FunctionDef {
                name: "foo".to_string(),
                args: vec!["X".to_string()],
                body: vec![ASTNode::Id("X".to_string())],
            },
        ];

        let mut sem = SemanticAnalyzer::new();
        sem.analyze_all(&nodes);

        assert!(sem.errors.is_empty(), "ошибок быть не должно: {:?}", sem.errors);
        assert!(sem.macros.contains_key("PI"), "макрос PI должен быть собран");

        let local = sem.functions.get("foo/1").expect("foo/1 должен быть в таблице");
        assert!(local.defined, "локальная функция должна быть помечена как defined=true");
        assert_eq!(local.arity, 1);
        assert_eq!(local.line, 0);

        let imported = sem.functions.get("map/2").expect("map/2 должен быть в таблице");
        assert!(!imported.defined, "импорт должен быть помечен как defined=false");
        assert_eq!(imported.arity, 2);
        assert_eq!(imported.line, 0);
    }

    #[test]
    fn test_semantic_stage1_duplicate_function_definition() {
        let nodes = vec![
            ASTNode::FunctionDef {
                name: "foo".to_string(),
                args: vec!["X".to_string()],
                body: vec![ASTNode::Id("X".to_string())],
            },
            ASTNode::FunctionDef {
                name: "foo".to_string(),
                args: vec!["Y".to_string()],
                body: vec![ASTNode::Id("Y".to_string())],
            },
        ];

        let mut sem = SemanticAnalyzer::new();
        sem.analyze_all(&nodes);

        assert_eq!(sem.errors.len(), 1, "ожидалась одна ошибка на дубль функции");
        assert!(
            sem.errors[0].message.contains("foo/1") && sem.errors[0].message.contains("повторно"),
            "текст ошибки должен указывать на повторное определение foo/1"
        );
    }

    #[test]
    fn test_semantic_stage2_missing_local_call() {
        let src = "-module(m).\n-export([main/0]).\nmain() -> X = missing_local(), X.";
        let mut lexer = Lexer::new(src.to_string());
        let tokens = lexer.tokenize();
        let mut parser = Parser::new(tokens);
        let nodes = parser.parse_all();

        let mut sem = SemanticAnalyzer::new();
        sem.analyze_all(&nodes);

        assert!(
            sem.errors.iter().any(|e| e.message.contains("Вызов неопределённой функции missing_local/0")),
            "должна быть ошибка на вызов отсутствующей локальной функции"
        );
    }

    #[test]
    fn test_semantic_stage2_missing_export() {
        let src = "-module(m).\n-export([main/0, missing_export/0]).\nmain() -> ok.";
        let mut lexer = Lexer::new(src.to_string());
        let tokens = lexer.tokenize();
        let mut parser = Parser::new(tokens);
        let nodes = parser.parse_all();

        let mut sem = SemanticAnalyzer::new();
        sem.analyze_all(&nodes);

        assert!(
            sem.errors.iter().any(|e| e.message.contains("Экспортируется неопределённая функция missing_export/0")),
            "должна быть ошибка на экспорт отсутствующей функции"
        );
    }

    #[test]
    fn test_semantic_stage2_ok_calls_and_exports() {
        let src = "-module(m).\n-export([main/0, helper/0]).\nhelper() -> ok.\nmain() -> X = helper(), X.";
        let mut lexer = Lexer::new(src.to_string());
        let tokens = lexer.tokenize();
        let mut parser = Parser::new(tokens);
        let nodes = parser.parse_all();

        let mut sem = SemanticAnalyzer::new();
        sem.analyze_all(&nodes);

        assert!(
            sem.errors.is_empty(),
            "для валидных вызовов/экспортов ошибок быть не должно: {:?}",
            sem.errors
        );
    }

    #[test]
    fn test_semantic_stage3_unbound_variable_warning() {
        let src = "-module(m).\n-export([f/0]).\nf() -> X = Y, X.";
        let mut lexer = Lexer::new(src.to_string());
        let tokens = lexer.tokenize();
        let mut parser = Parser::new(tokens);
        let nodes = parser.parse_all();

        let mut sem = SemanticAnalyzer::new();
        sem.analyze_all(&nodes);

        assert!(
            sem.warnings
                .iter()
                .any(|w| w.message.contains("Переменная 'Y' используется до привязки")),
            "должно быть предупреждение о Y до привязки"
        );
    }

    #[test]
    fn test_semantic_stage3_function_arg_is_bound() {
        let src = "-module(m).\n-export([id/1]).\nid(X) -> X.";
        let mut lexer = Lexer::new(src.to_string());
        let tokens = lexer.tokenize();
        let mut parser = Parser::new(tokens);
        let nodes = parser.parse_all();

        let mut sem = SemanticAnalyzer::new();
        sem.analyze_all(&nodes);

        assert!(
            sem.warnings.is_empty(),
            "для аргумента функции предупреждений быть не должно: {:?}",
            sem.warnings
        );
    }

    #[test]
    fn test_semantic_stage3_case_scope_no_leak() {
        let src = "-module(m).\n-export([case_ok/0, case_leak/0]).\ncase_ok() -> case 1 of X -> X end.\ncase_leak() -> case 1 of X -> ok end, X.";
        let mut lexer = Lexer::new(src.to_string());
        let tokens = lexer.tokenize();
        let mut parser = Parser::new(tokens);
        let nodes = parser.parse_all();

        let mut sem = SemanticAnalyzer::new();
        sem.analyze_all(&nodes);

        let leak_warning_count = sem
            .warnings
            .iter()
            .filter(|w| w.message.contains("Переменная 'X' используется до привязки"))
            .count();

        assert_eq!(
            leak_warning_count, 1,
            "должно быть ровно одно предупреждение для X, который не должен протекать из case"
        );
    }

    #[test]
    fn test_semantic_stage4_macro_undefined_error() {
        let src = "-module(m).\n-export([main/0]).\nmain() -> ?UNDEF.";
        let mut lexer = Lexer::new(src.to_string());
        let tokens = lexer.tokenize();
        let mut parser = Parser::new(tokens);
        let nodes = parser.parse_all();

        let mut sem = SemanticAnalyzer::new();
        sem.analyze_all(&nodes);

        assert!(
            sem.errors
                .iter()
                .any(|e| e.message.contains("Макрос ?UNDEF не определён")),
            "должна быть ошибка для неопределённого макроса"
        );
    }

    #[test]
    fn test_semantic_stage4_macro_defined_ok() {
        let src = "-module(m).\n-export([main/0]).\n-define(PI, 3.14).\nmain() -> ?PI.";
        let mut lexer = Lexer::new(src.to_string());
        let tokens = lexer.tokenize();
        let mut parser = Parser::new(tokens);
        let nodes = parser.parse_all();

        let mut sem = SemanticAnalyzer::new();
        sem.analyze_all(&nodes);

        assert!(
            sem.errors.is_empty(),
            "для определённого макроса ошибок быть не должно: {:?}",
            sem.errors
        );
    }
}

// ==================== ОСНОВНАЯ ПРОГРАММА ====================

#[cfg(windows)]
fn setup_utf8_console() {
    extern "system" {
        fn SetConsoleOutputCP(wCodePageID: u32) -> i32;
        fn SetConsoleCP(wCodePageID: u32) -> i32;
    }
    unsafe {
        SetConsoleOutputCP(65001);
        SetConsoleCP(65001);
    }
}

fn main() {
    #[cfg(windows)]
    setup_utf8_console();

    let args: Vec<String> = env::args().collect();

    if args.len() > 1 {
        let filename = &args[1];
        println!("Чтение из файла: {}", filename);

        match fs::read_to_string(filename) {
            Ok(content) => {
                process_code(&content);
            }
            Err(e) => {
                eprintln!("Ошибка чтения файла: {}", e);
            }
        }
    } else {
        println!("ЛЕКСИЧЕСКИЙ И СИНТАКСИЧЕСКИЙ АНАЛИЗ ERLANG (LL(1))");
        // println!("{}", "=".repeat(60));

        let test_cases = vec![
            ("COST = (PRICE + TAX) * 0.98", "Пример 1: Вычисление стоимости с налогом"),
            ("RESULT = ((A + B) * C - D) / E", "Пример 2: Сложное арифметическое выражение"),
            ("VALUE = 1 + 2 * 3 - 4 / 5", "Пример 3: Многоуровневое выражение"),
            ("DATA = (X + Y * Z) * (A + B * C)", "Пример 4: Вложенные скобки"),
        ];

        for (code, description) in test_cases {
            //  println!("\n{}", "=".repeat(60));
            println!("ТЕСТ: {}", description);
            println!("Код: {}", code);
            // println!("{}", "-".repeat(50));
            process_code(code);
        }
    }
}

fn process_code(code: &str) {
    let mut lexer = Lexer::new(code.to_string());
    let tokens = lexer.tokenize();

    print_tokens(&tokens);
    lexer.print_keywords();
    lexer.print_constants();
    lexer.print_delimiters();
    lexer.print_operators();
    lexer.print_errors();

    // println!("\n{}", "=".repeat(60));
    println!("СИНТАКСИЧЕСКИЙ АНАЛИЗ (LL(1) метод)");
    // println!("{}", "=".repeat(60));

    let mut parser = Parser::new(tokens);
    let nodes = parser.parse_all();

    if nodes.is_empty() {
        println!("\nНе удалось разобрать ни одного выражения.");
        parser.print_parse_errors();
        return;
    }

    for (i, node) in nodes.iter().enumerate() {
        println!("\nВыражение {} из {}:", i + 1, nodes.len());
        node.print_tree();
    }
    parser.print_parse_errors();

    // println!("\n{}", "=".repeat(60));
    println!("СЕМАНТИЧЕСКИЙ АНАЛИЗ");
    // println!("{}", "=".repeat(60));

    let mut sem = SemanticAnalyzer::new();
    sem.analyze_all(&nodes);
    sem.print_results();

    // println!("\n{}", "=".repeat(60));
    println!("ИНТЕРПРЕТАЦИЯ");
    // println!("{}", "=".repeat(60));

    let mut interpreter = Interpreter::new();
    match interpreter.run_all(&nodes) {
        Ok(val) => println!("\nРезультат: {}", val),
        Err(e) => eprintln!("\nОшибка выполнения: {}", e),
    }
    if !interpreter.output.is_empty() {
        println!("\nВывод программы:\n{}", interpreter.output.join(""));
    }
}
