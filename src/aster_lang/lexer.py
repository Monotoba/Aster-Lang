from __future__ import annotations

from dataclasses import dataclass
from enum import Enum, auto


class TokenKind(Enum):
    """Token kinds for the Aster language."""

    # Keywords
    FN = auto()
    USE = auto()
    AS = auto()
    TYPEALIAS = auto()
    TRAIT = auto()
    IMPL = auto()
    MUT = auto()
    IF = auto()
    ELSE = auto()
    WHILE = auto()
    FOR = auto()
    IN = auto()
    MATCH = auto()
    RETURN = auto()
    BREAK = auto()
    CONTINUE = auto()
    PUB = auto()
    TRUE = auto()
    FALSE = auto()
    NIL = auto()
    NOT = auto()
    AND = auto()
    OR = auto()
    SELF = auto()
    EFFECT = auto()
    EXTERN = auto()

    # Operators
    ASSIGN = auto()  # <-
    BIND = auto()  # :=
    ARROW = auto()  # ->
    EQ = auto()  # ==
    NE = auto()  # !=
    EQUALS = auto()  # = (single, used in type aliases)
    LT = auto()  # <
    LE = auto()  # <=
    GT = auto()  # >
    GE = auto()  # >=
    PLUS = auto()  # +
    MINUS = auto()  # -
    STAR = auto()  # *
    SLASH = auto()  # /
    PERCENT = auto()  # %
    AMP = auto()  # &
    DOT = auto()  # .
    PIPE = auto()  # |
    BANG = auto()  # ! (effect annotation)
    CARET = auto()  # ^
    TILDE = auto()  # ~
    SHL = auto()  # <<
    SHR = auto()  # >>

    # Delimiters
    LPAREN = auto()  # (
    RPAREN = auto()  # )
    LBRACKET = auto()  # [
    RBRACKET = auto()  # ]
    LBRACE = auto()  # {
    RBRACE = auto()  # }
    COLON = auto()  # :
    COMMA = auto()  # ,

    # Literals
    INTEGER = auto()
    STRING = auto()
    FSTRING = auto()
    DSTRING = auto()
    IDENTIFIER = auto()

    # Indentation
    INDENT = auto()
    DEDENT = auto()
    NEWLINE = auto()

    # Special
    EOF = auto()
    COMMENT = auto()
    ERROR = auto()  # Invalid input; the token text holds the error message


# Keyword map for quick lookup
KEYWORDS = {
    "fn": TokenKind.FN,
    "use": TokenKind.USE,
    "as": TokenKind.AS,
    "typealias": TokenKind.TYPEALIAS,
    "trait": TokenKind.TRAIT,
    "impl": TokenKind.IMPL,
    "mut": TokenKind.MUT,
    "if": TokenKind.IF,
    "else": TokenKind.ELSE,
    "while": TokenKind.WHILE,
    "for": TokenKind.FOR,
    "in": TokenKind.IN,
    "match": TokenKind.MATCH,
    "return": TokenKind.RETURN,
    "break": TokenKind.BREAK,
    "continue": TokenKind.CONTINUE,
    "pub": TokenKind.PUB,
    "true": TokenKind.TRUE,
    "false": TokenKind.FALSE,
    "nil": TokenKind.NIL,
    "not": TokenKind.NOT,
    "and": TokenKind.AND,
    "or": TokenKind.OR,
    "Self": TokenKind.SELF,
    "effect": TokenKind.EFFECT,
    "extern": TokenKind.EXTERN,
}


@dataclass(slots=True, frozen=True)
class SourceLocation:
    """Source location information for a token."""

    line: int  # 1-based line number
    column: int  # 0-based column number
    offset: int  # 0-based byte offset in source


@dataclass(slots=True)
class Token:
    """A lexical token with source location information."""

    kind: TokenKind
    text: str
    start: SourceLocation
    end: SourceLocation

    def __repr__(self) -> str:
        return f"Token({self.kind.name}, {self.text!r}, {self.start.line}:{self.start.column})"


@dataclass(slots=True)
class LexerState:
    """Serializable lexer state for speculative parsing."""

    pos: int
    line: int
    column: int
    indent_stack: list[int]
    pending_tokens: list[Token]
    at_line_start: bool
    comments: list[tuple[int, int, str]]


class Lexer:
    """Indentation-aware lexer for the Aster language."""

    def __init__(self, source: str) -> None:
        self.source = source
        self.pos = 0
        self.line = 1
        self.column = 0
        self.indent_stack: list[int] = [0]  # Stack of indentation levels
        self.pending_tokens: list[Token] = []  # Tokens to emit before next token
        self.at_line_start = True  # Track if we're at the start of a line
        self.comments: list[tuple[int, int, str]] = []  # (line, col, text) for each comment

    def current_location(self) -> SourceLocation:
        """Get the current source location."""
        return SourceLocation(line=self.line, column=self.column, offset=self.pos)

    def peek(self, offset: int = 0) -> str:
        """Peek at a character without consuming it."""
        pos = self.pos + offset
        return self.source[pos] if pos < len(self.source) else ""

    def advance(self) -> str:
        """Consume and return the current character."""
        if self.pos >= len(self.source):
            return ""
        ch = self.source[self.pos]
        self.pos += 1
        if ch == "\n":
            self.line += 1
            self.column = 0
            self.at_line_start = True
        else:
            self.column += 1
        return ch

    def skip_whitespace(self) -> None:
        """Skip whitespace except newlines."""
        while self.peek() and self.peek() in " \t\r":
            self.advance()

    def skip_comment(self) -> None:
        """Skip a comment to end of line, capturing its text."""
        if self.peek() == "#":
            start_line = self.line
            start_col = self.column
            text: list[str] = []
            while self.peek() and self.peek() != "\n":
                text.append(self.advance())
            self.comments.append((start_line, start_col, "".join(text)))

    def read_string(self, raw: bool = False) -> str | None:
        """Read a string literal with escape sequences (unless raw=True).

        Returns None if the input ends before the closing quote.
        """
        result = []
        self.advance()  # Skip opening quote
        while self.peek() and self.peek() != '"':
            if not raw and self.peek() == "\\":
                self.advance()
                next_ch = self.advance()
                if next_ch == "n":
                    result.append("\n")
                elif next_ch == "r":
                    result.append("\r")
                elif next_ch == "t":
                    result.append("\t")
                elif next_ch == "\\":
                    result.append("\\")
                elif next_ch == '"':
                    result.append('"')
                else:
                    result.append(next_ch)
            else:
                result.append(self.advance())
        if self.peek() != '"':
            return None
        self.advance()  # Skip closing quote
        return "".join(result)

    def read_number(self) -> str:
        """Read an integer literal."""
        result = []
        while self.peek().isdigit():
            result.append(self.advance())
        return "".join(result)

    def read_identifier(self) -> str:
        """Read an identifier or keyword."""
        result = []
        # First character: letter or underscore
        if self.peek().isalpha() or self.peek() == "_":
            result.append(self.advance())
        # Remaining characters: letters, digits, underscores
        while self.peek().isalnum() or self.peek() == "_":
            result.append(self.advance())
        return "".join(result)

    def handle_indentation(self) -> None:
        """Handle indentation at the start of a line."""
        if not self.at_line_start:
            return

        # At EOF or start of file, just mark not at line start
        if self.pos >= len(self.source):
            self.at_line_start = False
            return

        # Skip blank lines and comment-only lines without processing indentation
        while self.pos < len(self.source):
            # Count leading spaces
            indent = 0
            while self.peek() == " ":
                self.advance()
                indent += 1

            # Check if this is a blank line or comment-only line
            if self.peek() == "\n":
                # Blank line - consume newline and continue
                self.advance()
                continue
            elif self.peek() == "#":
                # Comment line - skip to end
                self.skip_comment()
                if self.peek() == "\n":
                    self.advance()
                continue
            elif self.peek() == "":
                # EOF reached
                self.at_line_start = False
                return
            else:
                # Real content found - process indentation
                self.at_line_start = False
                current_indent = self.indent_stack[-1]

                if indent > current_indent:
                    # Increased indentation
                    self.indent_stack.append(indent)
                    start = self.current_location()
                    self.pending_tokens.append(Token(TokenKind.INDENT, "", start, start))
                elif indent < current_indent:
                    # Decreased indentation
                    while self.indent_stack and self.indent_stack[-1] > indent:
                        self.indent_stack.pop()
                        start = self.current_location()
                        self.pending_tokens.append(Token(TokenKind.DEDENT, "", start, start))
                return

        # Reached EOF in loop
        self.at_line_start = False

    def next_token(self) -> Token:
        """Get the next token from the source."""
        # Return pending tokens first
        if self.pending_tokens:
            return self.pending_tokens.pop(0)

        # Handle indentation at line start
        self.handle_indentation()
        if self.pending_tokens:
            return self.pending_tokens.pop(0)

        # Skip whitespace (but not newlines)
        self.skip_whitespace()

        start = self.current_location()

        # End of file
        if self.pos >= len(self.source):
            # Emit any remaining DEDENTs
            if len(self.indent_stack) > 1:
                self.indent_stack.pop()
                return Token(TokenKind.DEDENT, "", start, start)
            return Token(TokenKind.EOF, "", start, start)

        ch = self.peek()

        # Inline comment: capture and recurse to the next real token
        if ch == "#":
            self.skip_comment()
            return self.next_token()

        # Newline
        if ch == "\n":
            self.advance()
            return Token(TokenKind.NEWLINE, "\n", start, self.current_location())

        # String literal (standard, f-string, or d-string)
        if ch == '"':
            text = self.read_string()
            return self.string_token(TokenKind.STRING, text, start)
        if ch == "f" and self.peek(1) == '"':
            self.advance()  # skip 'f'
            text = self.read_string(raw=True)  # read as raw to preserve { }
            return self.string_token(TokenKind.FSTRING, text, start)
        if ch == "d" and self.peek(1) == '"':
            self.advance()  # skip 'd'
            text = self.read_string(raw=True)  # read as raw
            return self.string_token(TokenKind.DSTRING, text, start)

        # Number
        if ch.isdigit():
            text = self.read_number()
            return Token(TokenKind.INTEGER, text, start, self.current_location())

        # Identifier or keyword
        if ch.isalpha() or ch == "_":
            text = self.read_identifier()
            kind = KEYWORDS.get(text, TokenKind.IDENTIFIER)
            return Token(kind, text, start, self.current_location())

        # Two-character operators
        if ch == ":" and self.peek(1) == "=":
            self.advance()
            self.advance()
            return Token(TokenKind.BIND, ":=", start, self.current_location())

        if ch == "<" and self.peek(1) == "-":
            self.advance()
            self.advance()
            return Token(TokenKind.ASSIGN, "<-", start, self.current_location())

        if ch == "-" and self.peek(1) == ">":
            self.advance()
            self.advance()
            return Token(TokenKind.ARROW, "->", start, self.current_location())

        if ch == "=" and self.peek(1) == "=":
            self.advance()
            self.advance()
            return Token(TokenKind.EQ, "==", start, self.current_location())

        if ch == "!" and self.peek(1) == "=":
            self.advance()
            self.advance()
            return Token(TokenKind.NE, "!=", start, self.current_location())

        if ch == "<" and self.peek(1) == "=":
            self.advance()
            self.advance()
            return Token(TokenKind.LE, "<=", start, self.current_location())

        if ch == ">" and self.peek(1) == "=":
            self.advance()
            self.advance()
            return Token(TokenKind.GE, ">=", start, self.current_location())

        if ch == "<" and self.peek(1) == "<":
            self.advance()
            self.advance()
            return Token(TokenKind.SHL, "<<", start, self.current_location())

        if ch == ">" and self.peek(1) == ">":
            self.advance()
            self.advance()
            return Token(TokenKind.SHR, ">>", start, self.current_location())

        # Single-character tokens
        single_char_tokens = {
            "(": TokenKind.LPAREN,
            ")": TokenKind.RPAREN,
            "[": TokenKind.LBRACKET,
            "]": TokenKind.RBRACKET,
            "{": TokenKind.LBRACE,
            "}": TokenKind.RBRACE,
            ":": TokenKind.COLON,
            ",": TokenKind.COMMA,
            "+": TokenKind.PLUS,
            "-": TokenKind.MINUS,
            "*": TokenKind.STAR,
            "/": TokenKind.SLASH,
            "%": TokenKind.PERCENT,
            "&": TokenKind.AMP,
            ".": TokenKind.DOT,
            "|": TokenKind.PIPE,
            "^": TokenKind.CARET,
            "~": TokenKind.TILDE,
            "<": TokenKind.LT,
            ">": TokenKind.GT,
            "=": TokenKind.EQUALS,
            "!": TokenKind.BANG,
        }

        if ch in single_char_tokens:
            kind = single_char_tokens[ch]
            self.advance()
            return Token(kind, ch, start, self.current_location())

        # A UTF-8 byte order mark at the start of the file is not source text
        if ch == "\ufeff" and self.pos == 0:
            self.advance()
            return self.next_token()

        # Unknown character: report it instead of silently dropping it
        self.advance()
        return Token(
            TokenKind.ERROR,
            f"Unexpected character {ch!r}",
            start,
            self.current_location(),
        )

    def string_token(self, kind: TokenKind, text: str | None, start: SourceLocation) -> Token:
        """Build a string token, or an ERROR token if the literal was not closed."""
        if text is None:
            return Token(
                TokenKind.ERROR,
                "Unterminated string literal",
                start,
                self.current_location(),
            )
        return Token(kind, text, start, self.current_location())

    def tokenize_all(self) -> list[Token]:
        """Tokenize the entire source and return all tokens."""
        tokens = []
        while True:
            token = self.next_token()
            tokens.append(token)
            if token.kind == TokenKind.EOF:
                break
        return tokens

    def snapshot(self) -> LexerState:
        """Capture lexer state for backtracking."""
        return LexerState(
            pos=self.pos,
            line=self.line,
            column=self.column,
            indent_stack=self.indent_stack.copy(),
            pending_tokens=self.pending_tokens.copy(),
            at_line_start=self.at_line_start,
            comments=self.comments.copy(),
        )

    def restore(self, state: LexerState) -> None:
        """Restore lexer state from a snapshot."""
        self.pos = state.pos
        self.line = state.line
        self.column = state.column
        self.indent_stack = state.indent_stack.copy()
        self.pending_tokens = state.pending_tokens.copy()
        self.at_line_start = state.at_line_start
        self.comments = state.comments.copy()


def tokenize(source: str) -> list[Token]:
    """Tokenize source code into a list of tokens."""
    lexer = Lexer(source)
    return lexer.tokenize_all()
