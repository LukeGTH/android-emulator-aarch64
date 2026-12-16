#!/usr/bin/env python3
"""Patch AOSP emulator sources for gcc/libstdc++ cross builds.

The emulator is written against clang/libc++, whose headers include many
standard headers transitively. When cross-compiling with gcc/libstdc++
(the toolchain AOSP uses for the linux-aarch64 target), those transitive
includes are missing and the build fails with errors like
"'sleep_for' is not a member of 'std::this_thread'".

This script scans C++ sources and adds any missing standard <header>
includes for std:: symbols the file uses. Idempotent: files already
containing the include are left untouched.
"""

import re
import sys
from pathlib import Path

# regex (searched in file text) -> header to include
SYMBOL_MAP = [
    (r"\bstd::this_thread\b", "thread"),
    (r"\bstd::thread\b", "thread"),
    (r"\bstd::(atomic|atomic_[a-z]+|memory_order_[a-z_]+)\b", "atomic"),
    (r"\bstd::(clamp|sort|stable_sort|find_if|find|min_element|max_element"
     r"|transform|for_each|remove_if|copy_if|reverse|fill|count_if"
     r"|unique|partition|merge|set_difference|set_intersection)\b", "algorithm"),
    (r"\bstd::(min|max|minmax)\s*\(", "algorithm"),
    (r"\bstd::(accumulate|iota|partial_sum)\b", "numeric"),
    (r"\bstd::numeric_limits\b", "limits"),
    (r"\bstd::(unique_ptr|shared_ptr|weak_ptr|make_unique|make_shared"
     r"|enable_shared_from_this|dynamic_pointer_cast)\b", "memory"),
    (r"\bstd::(function|bind|placeholders|ref|cref|mem_fn)\b", "functional"),
    (r"\bstd::(string|wstring|u16string|u32string|to_string|string_view)\b", "string"),
    (r"\bstd::(ostringstream|istringstream|stringstream)\b", "sstream"),
    (r"\bstd::(ofstream|ifstream|fstream)\b", "fstream"),
    (r"\bstd::vector\b", "vector"),
    (r"\bstd::(deque|queue|stack|priority_queue|array)\b", "deque"),
    (r"\bstd::(map|multimap|unordered_map|unordered_multimap)\b", "map"),
    (r"\bstd::(set|multiset|unordered_set|unordered_multiset)\b", "set"),
    (r"\bstd::(pair|make_pair|swap|exchange)\b", "utility"),
    (r"\bstd::(mutex|lock_guard|unique_lock|scoped_lock|once_flag|call_once"
     r"|recursive_mutex|defer_lock)\b", "mutex"),
    (r"\bstd::(shared_mutex|shared_lock|shared_timed_mutex)\b", "shared_mutex"),
    (r"\bstd::condition_variable\b", "condition_variable"),
    (r"\bstd::(future|promise|async|packaged_task|shared_future)\b", "future"),
    (r"\bstd::chrono\b", "chrono"),
    (r"\bstd::(runtime_error|logic_error|out_of_range|invalid_argument"
     r"|domain_error|length_error|overflow_error)\b", "stdexcept"),
    (r"\bstd::(uint8_t|uint16_t|uint32_t|uint64_t|int8_t|int16_t|int32_t"
     r"|int64_t|intptr_t|uintptr_t|size_t)\b", "cstdint"),
    (r"\bPRI[u dxX](64|32|16|8)\b", "cinttypes"),
    (r"\bstd::(strlen|strcpy|strncpy|strcmp|strncmp|strcat|strstr|strerror)\b", "cstring"),
    (r"\bstd::(memcpy|memset|memmove|memcmp)\b", "cstring"),
    (r"\bstd::(printf|fprintf|sprintf|snprintf|fopen|fclose|fread|fwrite"
     r"|remove|rename|tmpfile|popen|pclose)\b", "cstdio"),
    (r"\bstd::(cout|cerr|clog|endl)\b", "iostream"),
    (r"\bstd::filesystem\b", "filesystem"),
    (r"\bstd::(regex|smatch|cmatch|regex_match|regex_search|regex_replace)\b", "regex"),
    (r"\bstd::(list|forward_list)\b", "list"),
    (r"\bstd::(bitset|optional|variant|any|tuple|get<)\b", "optional"),
    (r"\bstd::(is_same|is_integral|enable_if|conditional|decay|remove_cv"
     r"|remove_reference|is_base_of)\b", "type_traits"),
]

INCLUDE_RE_T = r"#\s*include\s*<%s>"

# extensions considered C++; directories never touched
CPP_EXTS = {".cpp", ".cc", ".cxx", ".c++", ".h", ".hh", ".hpp", ".hxx", ".inl"}
SKIP_DIRS = {".git", "objs", ".repo", "prebuilts"}


def insert_include(text: str, header: str) -> str:
    lines = text.split("\n")
    inc_re = re.compile(r"\s*#\s*include")
    idx = [i for i, l in enumerate(lines[:500]) if inc_re.match(l)]
    if idx:
        at = idx[-1] + 1
    else:
        # no includes: place after leading shebang/#pragma once/comment block
        at = 0
        if lines and lines[0].startswith("#!"):
            at = 1
        while at < len(lines) and (
            lines[at].startswith("#pragma once")
            or (at == 0 and lines[at].startswith("#!"))
        ):
            at += 1
    lines.insert(at, "#include <%s>" % header)
    return "\n".join(lines)


def main(root: str) -> None:
    root = Path(root)
    if not root.is_dir():
        print(f"root {root} not found", file=sys.stderr)
        sys.exit(1)
    total_files = 0
    total_edits = 0
    for path in root.rglob("*"):
        if path.suffix not in CPP_EXTS:
            continue
        if any(part in SKIP_DIRS for part in path.parts):
            continue
        try:
            text = path.read_text(encoding="utf-8", errors="surrogateescape")
        except OSError:
            continue
        missing = []
        for pattern, header in SYMBOL_MAP:
            if re.search(INCLUDE_RE_T % re.escape(header), text):
                continue  # already included
            if re.search(pattern, text):
                missing.append(header)
        if not missing:
            continue
        for header in sorted(set(missing), reverse=True):
            text = insert_include(text, header)
        path.write_text(text, encoding="utf-8", errors="surrogateescape")
        total_files += 1
        total_edits += len(set(missing))
    print(f"patched {total_files} files, {total_edits} includes added")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else ".")
