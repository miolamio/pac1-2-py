# Copyright (c) 2026 Anthony Vdovitchenko
# https://t.me/aiwizards
# PAC1 Competition Agent

import json
import shlex

from bitgn.vm.pcm_pb2 import (
    AnswerRequest,
    ContextRequest,
    DeleteRequest,
    FindRequest,
    ListRequest,
    MkDirRequest,
    MoveRequest,
    Outcome,
    ReadRequest,
    SearchRequest,
    TreeRequest,
    WriteRequest,
)
from google.protobuf.json_format import MessageToDict

OUTCOME_BY_NAME = {
    "OUTCOME_OK": Outcome.OUTCOME_OK,
    "OUTCOME_DENIED_SECURITY": Outcome.OUTCOME_DENIED_SECURITY,
    "OUTCOME_NONE_CLARIFICATION": Outcome.OUTCOME_NONE_CLARIFICATION,
    "OUTCOME_NONE_UNSUPPORTED": Outcome.OUTCOME_NONE_UNSUPPORTED,
    "OUTCOME_ERR_INTERNAL": Outcome.OUTCOME_ERR_INTERNAL,
}


def dispatch(vm, tool_call, skill_loader, read_cache, gate=None):
    name = tool_call.function.name
    args = json.loads(tool_call.function.arguments)

    # Security gate pre-check
    if gate:
        block = gate.check(name, args)
        if block:
            return block

    # Skill tools
    if name == "load_skill":
        return skill_loader.load_skill(args["name"])
    if name == "read_skill_file":
        return skill_loader.read_skill_file(args["skill_name"], args["path"])
    if name == "list_skill_files":
        return skill_loader.list_skill_files(args["skill_name"])

    # VM tools
    if name == "read":
        return _dispatch_read(vm, args, read_cache)
    if name == "write":
        return _dispatch_write(vm, args, read_cache)
    if name == "tree":
        return _dispatch_tree(vm, args)
    if name == "list":
        return _dispatch_list(vm, args)
    if name == "find":
        return _dispatch_find(vm, args)
    if name == "search":
        return _dispatch_search(vm, args)
    if name == "delete":
        return _dispatch_delete(vm, args)
    if name == "mkdir":
        return _dispatch_mkdir(vm, args)
    if name == "move":
        return _dispatch_move(vm, args)
    if name == "count_matches":
        return _dispatch_count_matches(vm, args, read_cache)
    if name == "context":
        return _dispatch_context(vm)

    # Meta tools
    if name == "report_completion":
        if gate:
            args["message"] = gate.check_completion(args.get("message", ""))
        return _dispatch_report(vm, args)

    return f"Error: unknown tool '{name}'"


def _dispatch_read(vm, args, read_cache):
    path = args["path"]
    if path in read_cache:
        return f"[cached: {path}, {len(read_cache[path])} chars]"
    result = vm.read(ReadRequest(path=path))
    read_cache[path] = result.content
    return f"cat {path}\n{result.content}"


def _dispatch_write(vm, args, read_cache):
    path = args["path"]
    content = args["content"]
    result = vm.write(WriteRequest(path=path, content=content))
    read_cache.pop(path, None)
    return f"wrote {path} ({len(content)} chars)"


def _dispatch_tree(vm, args):
    root = args.get("root", "/")
    level = args.get("level", 2)
    result = vm.tree(TreeRequest(root=root, level=level))
    return _format_tree(result.root, root, level)


def _dispatch_list(vm, args):
    path = args["path"]
    result = vm.list(ListRequest(name=path))
    if not result.entries:
        return f"ls {path}\n."
    lines = []
    for entry in result.entries:
        lines.append(f"{entry.name}/" if entry.is_dir else entry.name)
    return f"ls {path}\n" + "\n".join(lines)


def _dispatch_find(vm, args):
    result = vm.find(FindRequest(
        root=args.get("root", "/"),
        name=args["name"],
        type={"all": 0, "files": 1, "dirs": 2}.get(args.get("kind", "all"), 0),
        limit=args.get("limit", 10),
    ))
    return json.dumps(MessageToDict(result), indent=2)


def _dispatch_search(vm, args):
    result = vm.search(SearchRequest(
        root=args.get("root", "/"),
        pattern=args["pattern"],
        limit=args.get("limit", 10),
    ))
    lines = []
    for match in result.matches:
        lines.append(f"{match.path}:{match.line}:{match.line_text}")
    root = shlex.quote(args.get("root", "/"))
    pattern = shlex.quote(args["pattern"])
    return f"rg -n {pattern} {root}\n" + "\n".join(lines)


def _dispatch_delete(vm, args):
    vm.delete(DeleteRequest(path=args["path"]))
    return f"deleted {args['path']}"


def _dispatch_mkdir(vm, args):
    vm.mk_dir(MkDirRequest(path=args["path"]))
    return f"mkdir {args['path']}"


def _dispatch_move(vm, args):
    vm.move(MoveRequest(from_name=args["from_name"], to_name=args["to_name"]))
    return f"moved {args['from_name']} -> {args['to_name']}"


def _dispatch_context(vm):
    result = vm.context(ContextRequest())
    return json.dumps(MessageToDict(result), indent=2)


def _dispatch_count_matches(vm, args, read_cache):
    import re as _re
    path = args["path"]
    pattern = args["pattern"]
    if path in read_cache:
        content = read_cache[path]
    else:
        result = vm.read(ReadRequest(path=path))
        read_cache[path] = result.content
        content = result.content
    count = sum(1 for line in content.splitlines() if pattern.lower() in line.lower())
    return f"count_matches({path}, '{pattern}'): {count}"


def _dispatch_report(vm, args):
    vm.answer(AnswerRequest(
        message=args["message"],
        outcome=OUTCOME_BY_NAME[args["outcome"]],
        refs=args.get("grounding_refs", []),
    ))
    return "DONE"


def _format_tree_entry(entry, prefix="", is_last=True):
    branch = "└── " if is_last else "├── "
    lines = [f"{prefix}{branch}{entry.name}"]
    child_prefix = f"{prefix}{'    ' if is_last else '│   '}"
    children = list(entry.children)
    for idx, child in enumerate(children):
        lines.extend(_format_tree_entry(child, child_prefix, idx == len(children) - 1))
    return lines


def _format_tree(root, root_arg, level):
    if not root.name:
        return f"tree -L {level} {root_arg}\n."
    lines = [root.name]
    children = list(root.children)
    for idx, child in enumerate(children):
        lines.extend(_format_tree_entry(child, is_last=idx == len(children) - 1))
    return f"tree -L {level} {root_arg}\n" + "\n".join(lines)
