"""Fairino SDK imza çıkarıcı (AST tabanlı).

`fairino_fr3_sdk/Robot.py` ~14.400 satırdır ve bir LLM bağlamına sığmaz. Bu script
SDK'yı **çalıştırmadan** (import etmeden, sadece `ast` ile ayrıştırarak) tüm
sınıf/metot imzalarını ve docstring'lerin ilk satırını `api_signatures.md`
dosyasına yazar. Amaç: `.cursorrules` KURAL 1'deki "önce imzaya bak" akışını
token-dostu hâle getirmek.

Kullanım:

    cd backend
    python -m app.robot.extract_signatures            # varsayılan yollar
    python -m app.robot.extract_signatures --stdout   # dosyaya yazmadan göster
    python -m app.robot.extract_signatures --sdk <robot.py> --out <api.md>

Not: SDK vendor kodudur, bu script onu asla değiştirmez (salt okuma).
"""

from __future__ import annotations

import argparse
import ast
import sys
from dataclasses import dataclass, field
from pathlib import Path
from typing import Iterable, Optional

HERE = Path(__file__).resolve().parent
DEFAULT_SDK_PATH = HERE / "fairino_fr3_sdk" / "Robot.py"
DEFAULT_OUTPUT_PATH = HERE / "api_signatures.md"
DEFAULT_DOC_CHARS = 160


@dataclass
class FunctionInfo:
    """Tek bir fonksiyon/metot özeti."""

    name: str
    signature: str
    doc: str
    lineno: int
    is_async: bool = False

    @property
    def is_private(self) -> bool:
        return self.name.startswith("_") and not self.name.startswith("__")


@dataclass
class ClassInfo:
    """Tek bir sınıf özeti (metotlar + sınıf seviyesi sabitler)."""

    name: str
    bases: list[str]
    doc: str
    lineno: int
    methods: list[FunctionInfo] = field(default_factory=list)
    constants: list[str] = field(default_factory=list)


@dataclass
class ModuleSummary:
    """Bir modülün tamamının özeti — markdown üretiminin girdisi."""

    source_name: str
    total_lines: int
    doc: str
    classes: list[ClassInfo] = field(default_factory=list)
    functions: list[FunctionInfo] = field(default_factory=list)

    @property
    def method_count(self) -> int:
        return sum(len(c.methods) for c in self.classes)


def _condense(raw: Optional[str], max_chars: int = DEFAULT_DOC_CHARS) -> str:
    """Çok satırlı metni tek satırlık, kırpılmış bir özete indirir.

    SDK açıklamaları Çince ve `@brief`/`@param` etiketlidir; ilk boş olmayan
    satır alınır, markdown tabloyu bozmaması için `|` kaçırılır.
    """
    if not raw:
        return ""
    for line in raw.splitlines():
        text = line.strip().lstrip("@").strip()
        if not text:
            continue
        if text.lower().startswith("brief"):
            text = text[5:].strip()
        text = " ".join(text.split())
        if len(text) > max_chars:
            text = text[: max_chars - 1].rstrip() + "…"
        return text.replace("|", "\\|")
    return ""


def _first_doc_line(node: ast.AST, max_chars: int = DEFAULT_DOC_CHARS) -> str:
    """Düğümün kendi docstring'inin özeti (yoksa boş)."""
    if not isinstance(
        node, (ast.Module, ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef)
    ):
        return ""
    return _condense(ast.get_docstring(node, clean=True), max_chars)


def _string_literal(node: ast.stmt) -> Optional[str]:
    """Gövdedeki bağımsız string ifadesi (`\"\"\"@brief …\"\"\"`) → metni."""
    if isinstance(node, ast.Expr) and isinstance(node.value, ast.Constant):
        value = node.value.value
        if isinstance(value, str):
            return value
    return None


def _expr(node: Optional[ast.AST]) -> str:
    """AST düğümünü kaynak metne çevirir (varsayılan değerler/annotation için)."""
    if node is None:
        return ""
    try:
        return ast.unparse(node)
    except Exception:  # pragma: no cover — çok egzotik düğümler
        return "..."


def _render_signature(node: ast.FunctionDef | ast.AsyncFunctionDef) -> str:
    """`def` düğümünden okunabilir bir imza metni üretir (`self` dahil)."""
    args = node.args
    parts: list[str] = []

    positional = list(args.posonlyargs) + list(args.args)
    defaults: list[Optional[ast.expr]] = [None] * (
        len(positional) - len(args.defaults)
    ) + list(args.defaults)

    for index, arg in enumerate(positional):
        piece = arg.arg
        if arg.annotation is not None:
            piece += f": {_expr(arg.annotation)}"
        default = defaults[index]
        if default is not None:
            piece += f"={_expr(default)}"
        parts.append(piece)
        if args.posonlyargs and index == len(args.posonlyargs) - 1:
            parts.append("/")

    if args.vararg is not None:
        parts.append(f"*{args.vararg.arg}")
    elif args.kwonlyargs:
        parts.append("*")

    for arg, default in zip(args.kwonlyargs, args.kw_defaults):
        piece = arg.arg
        if arg.annotation is not None:
            piece += f": {_expr(arg.annotation)}"
        if default is not None:
            piece += f"={_expr(default)}"
        parts.append(piece)

    if args.kwarg is not None:
        parts.append(f"**{args.kwarg.arg}")

    rendered = f"{node.name}({', '.join(parts)})"
    if node.returns is not None:
        rendered += f" -> {_expr(node.returns)}"
    return rendered


def _class_constants(node: ast.ClassDef, limit: int = 12) -> list[str]:
    """Sınıf gövdesindeki basit sabit atamaları (`ERR_SUCCESS = 0` gibi)."""
    found: list[str] = []
    for item in node.body:
        targets: Iterable[ast.expr] = ()
        value: Optional[ast.expr] = None
        if isinstance(item, ast.Assign):
            targets, value = item.targets, item.value
        elif isinstance(item, ast.AnnAssign) and item.target is not None:
            targets, value = [item.target], item.value
        for target in targets:
            if isinstance(target, ast.Name) and isinstance(
                value, (ast.Constant, ast.Tuple, ast.List)
            ):
                found.append(f"{target.id} = {_expr(value)}")
        if len(found) >= limit:
            break
    return found[:limit]


def summarize_source(source: str, source_name: str, max_doc_chars: int = DEFAULT_DOC_CHARS) -> ModuleSummary:
    """Python kaynağını ayrıştırıp sınıf/fonksiyon özetini döner."""
    tree = ast.parse(source)
    summary = ModuleSummary(
        source_name=source_name,
        total_lines=len(source.splitlines()),
        doc=_first_doc_line(tree, max_doc_chars),
    )

    for node in tree.body:
        if isinstance(node, ast.ClassDef):
            info = ClassInfo(
                name=node.name,
                bases=[_expr(base) for base in node.bases],
                doc=_first_doc_line(node, max_doc_chars),
                lineno=node.lineno,
                constants=_class_constants(node),
            )
            # Fairino SDK, açıklamayı `def`'ten ÖNCE bağımsız bir string olarak
            # yazar (docstring değil). O metin, kendi docstring'i olmayan bir
            # sonraki metodun açıklaması sayılır.
            pending_doc = ""
            class_doc_seen = not bool(ast.get_docstring(node))
            for item in node.body:
                literal = _string_literal(item)
                if literal is not None:
                    if class_doc_seen:
                        pending_doc = _condense(literal, max_doc_chars)
                    class_doc_seen = True
                    continue
                if isinstance(item, (ast.FunctionDef, ast.AsyncFunctionDef)):
                    info.methods.append(
                        FunctionInfo(
                            name=item.name,
                            signature=_render_signature(item),
                            doc=_first_doc_line(item, max_doc_chars) or pending_doc,
                            lineno=item.lineno,
                            is_async=isinstance(item, ast.AsyncFunctionDef),
                        )
                    )
                pending_doc = ""
            summary.classes.append(info)
        elif isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            summary.functions.append(
                FunctionInfo(
                    name=node.name,
                    signature=_render_signature(node),
                    doc=_first_doc_line(node, max_doc_chars),
                    lineno=node.lineno,
                    is_async=isinstance(node, ast.AsyncFunctionDef),
                )
            )

    return summary


def render_markdown(summary: ModuleSummary, include_private: bool = False) -> str:
    """Özeti `api_signatures.md` içeriğine çevirir."""
    lines: list[str] = [
        f"# Fairino SDK — API İmza Özeti (`{summary.source_name}`)",
        "",
        "> **Otomatik üretilmiştir — elle düzenlemeyin.**",
        "> Yeniden üretmek için: `cd backend && python -m app.robot.extract_signatures`",
        "",
        f"- Kaynak satır sayısı: **{summary.total_lines}**",
        f"- Sınıf: **{len(summary.classes)}** · Metot: **{summary.method_count}** "
        f"· Modül seviyesi fonksiyon: **{len(summary.functions)}**",
        "",
        "Çağrı sözleşmesi (SDK örneklerinden doğrulanmıştır):",
        "",
        "- Bağlantı: `robot = Robot.RPC(\"192.168.58.2\")`; kontrol: `robot.is_conect`.",
        "- **Komut** metodları tek bir `int` hata kodu döner → `0` başarı.",
        "- **Sorgu** metodları `(error_code, data)` tuple döner.",
        "",
    ]
    if summary.doc:
        lines += [f"Modül açıklaması: {summary.doc}", ""]

    if summary.functions:
        lines += ["## Modül seviyesi fonksiyonlar", "", "| Satır | İmza | Açıklama |", "|---|---|---|"]
        for func in summary.functions:
            if func.is_private and not include_private:
                continue
            lines.append(f"| {func.lineno} | `{func.signature}` | {func.doc} |")
        lines.append("")

    lines += ["## Sınıflar", ""]
    for cls in summary.classes:
        bases = f"({', '.join(cls.bases)})" if cls.bases else ""
        lines += [f"### `class {cls.name}{bases}` — satır {cls.lineno}", ""]
        if cls.doc:
            lines += [cls.doc, ""]
        if cls.constants:
            lines += ["Sınıf sabitleri: " + ", ".join(f"`{c}`" for c in cls.constants), ""]

        visible = [m for m in cls.methods if include_private or not m.is_private]
        if not visible:
            lines += ["_(genel metot yok)_", ""]
            continue

        lines += [
            f"{len(visible)} metot:",
            "",
            "| Satır | İmza | Açıklama |",
            "|---|---|---|",
        ]
        for method in visible:
            prefix = "async " if method.is_async else ""
            lines.append(f"| {method.lineno} | `{prefix}{method.signature}` | {method.doc} |")
        lines.append("")

    return "\n".join(lines).rstrip() + "\n"


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Fairino SDK imza özeti üretir (AST).")
    parser.add_argument("--sdk", type=Path, default=DEFAULT_SDK_PATH, help="Kaynak SDK dosyası (Robot.py)")
    parser.add_argument("--out", type=Path, default=DEFAULT_OUTPUT_PATH, help="Üretilecek markdown dosyası")
    parser.add_argument("--include-private", action="store_true", help="_ ile başlayan metotları da yaz")
    parser.add_argument("--doc-chars", type=int, default=DEFAULT_DOC_CHARS, help="Açıklama kırpma uzunluğu")
    parser.add_argument("--stdout", action="store_true", help="Dosyaya yazmak yerine ekrana bas")
    return parser


def main(argv: Optional[list[str]] = None) -> int:
    args = build_parser().parse_args(argv)

    if not args.sdk.exists():
        print(f"HATA: SDK dosyası bulunamadı: {args.sdk}", file=sys.stderr)
        return 1

    source = args.sdk.read_text(encoding="utf-8", errors="replace")
    summary = summarize_source(source, args.sdk.name, max_doc_chars=args.doc_chars)
    markdown = render_markdown(summary, include_private=args.include_private)

    if args.stdout:
        print(markdown)
        return 0

    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(markdown, encoding="utf-8")
    print(
        f"{args.out} yazıldı — {len(summary.classes)} sınıf, {summary.method_count} metot "
        f"({summary.total_lines} satırlık kaynaktan)."
    )
    return 0


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())
