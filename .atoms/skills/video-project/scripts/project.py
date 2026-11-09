#!/usr/bin/env python3
"""Maintain a video project's creative nodes and observed generation results.

Standard library only: executable from a deployed Skill without a new tool server.
Every mutation uses an exclusive lock, optimistic revision check and atomic replace.
"""
from __future__ import annotations

from assembly_support import timeline_layout

import argparse
import copy
import fcntl
import hashlib
import json
import math
import os
import sys
import tempfile
from pathlib import Path
from typing import Any
from urllib.parse import urlsplit

# Extensible JSON records retain legacy and provider-specific fields.
Record = dict[str, Any]

KINDS = {"text", "image", "video", "audio"}
STATUSES = {"planned", "running", "unknown", "failed", "success"}


def require(condition: object, message: str) -> None:
    """Reject an invalid condition before persisting a mutation."""
    if not condition:
        raise ValueError(message)


def identifier(value: Any) -> str:
    """Validate and return a nonempty stable identifier."""
    require(isinstance(value, str) and bool(value.strip()), "ID must be a non-empty string")
    return value


def media(value: Record) -> Record:
    """Validate a media record without fetching its content."""
    require(isinstance(value, dict), "media must be an object")
    identifier(value.get("id"))
    require(value.get("kind") in KINDS - {"text"}, "Invalid media kind")
    url = value.get("url")
    path = value.get("path")
    require(bool(url) or bool(path), "media requires url or workspace path")
    if url:
        require(isinstance(url, str), "media URL must be a string")
        parsed = urlsplit(url)
        require(parsed.scheme in {"http", "https"} and bool(parsed.netloc), "Expected HTTP(S) media URL")
    if path:
        require(isinstance(path, str), "media path must be a string")
    return value


def number(value: Any, minimum: float = 0) -> bool:
    """Check for a finite non-boolean number above the minimum."""
    return isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(value) and value >= minimum


def clip_media(document: Record, clip: Record) -> Record:
    """Resolve a pinned timeline candidate without requiring adoption."""
    if "mediaId" in clip:
        identifier(clip["mediaId"])
        require("runId" not in clip and "outputId" not in clip, "Supplied clips cannot also reference a generated run")
        node = document["nodes"].get(clip.get("nodeId"), {})
        source = node.get("media", {})
        require(
            node.get("kind") == "video" and source.get("kind") == "video" and source.get("id") == clip["mediaId"],
            "Timeline requires the exact supplied video media ID",
        )
        return source
    run = document["runs"].get(clip.get("runId"), {})
    require(
        run.get("nodeId") == clip.get("nodeId") and run.get("status") == "success",
        "Timeline requires a successful run of its source node",
    )
    output = next((o for o in run["outputs"] if o["id"] == clip.get("outputId")), None)
    require(output is not None and output["kind"] == "video", "Timeline requires an existing video output")
    return output


CREATIVE_FIELDS = ("story", "script", "storyboards", "shots")


def creative_snapshot(document: Record) -> Record:
    """Copy the creative fields that actually exist in this project."""
    # Absent legacy records remain absent; do not manufacture recovered storyboards.
    return {key: copy.deepcopy(document[key]) for key in CREATIVE_FIELDS if key in document}


def ordered_records(value: list[Record], label: str) -> dict[str, Record]:
    """Index ordered records while rejecting missing or duplicate IDs."""
    require(isinstance(value, list), f"{label} must be an ordered array")
    result = {}
    for record in value:
        require(isinstance(record, dict), f"{label} entry must be an object")
        key = identifier(record.get("id"))
        require(key not in result, f"Duplicate {label} ID")
        result[key] = record
    return result


def id_list(value: list[str], label: str) -> list[str]:
    """Validate an ordered list of unique identifiers."""
    require(isinstance(value, list), f"{label} must be an ordered array")
    for item in value:
        identifier(item)
    require(len(set(value)) == len(value), f"Duplicate {label}")
    return value


def text_field(record: Record, key: str) -> None:
    """Require a nonempty text field."""
    require(isinstance(record.get(key), str) and bool(record[key].strip()), f"Requires non-empty {key}")


def creative_description(record: Record, legacy_fields: tuple[str, ...]) -> None:
    """Validate current prose or an unchanged legacy record; never migrate on read."""
    if "description" in record:
        text_field(record, "description")
    else:
        require(
            all(isinstance(record.get(key), str) and bool(record[key].strip()) for key in legacy_fields),
            "Requires non-empty description (legacy records may retain complete " + ", ".join(legacy_fields) + ")",
        )


def validate_creation(document: Record, ready: bool = False, node_id: str | None = None) -> None:
    """Check creative links and optionally require a generation-ready plan."""
    script = document.get("script", {})
    require(isinstance(script, dict), "script must be an object")
    if script:
        identifier(script.get("id"))
        identifier(script.get("version"))
    paragraphs = ordered_records(script.get("paragraphs", []), "paragraphs")
    for paragraph in paragraphs.values():
        text_field(paragraph, "text")
    boards = ordered_records(document.get("storyboards", []), "storyboards")
    for board in boards.values():
        refs = id_list(board.get("paragraphIds"), "paragraphIds")
        require(all(key in paragraphs for key in refs), "Storyboard references missing script paragraph")
        creative_description(board, ("subject", "composition", "state"))
        if "imageNodeId" in board:
            node = document["nodes"].get(board["imageNodeId"], {})
            require(node.get("kind") == "image", "Storyboard imageNodeId must reference an image node")
    shots = document.get("shots", [])
    assigned = set()
    covered = set()
    for shot in shots:
        if "description" in shot:
            text_field(shot, "description")
        refs = id_list(shot.get("storyboardIds", []), "storyboardIds")
        require(all(key in boards for key in refs), "Shot references missing storyboard")
        for key in refs:
            require(key not in assigned, "Storyboard belongs to more than one selected Shot")
            assigned.add(key)
            covered.update(boards[key]["paragraphIds"])
        if ready:
            require(bool(refs), "Every Shot needs ordered storyboards before story generation")
            require(bool(shot["nodeIds"]), "Every Shot needs a generation unit before story generation")
            creative_description(shot, ("intent", "action", "camera", "startState", "endState", "sound"))
            criteria = shot.get("acceptance")
            require(isinstance(criteria, list) and bool(criteria), "Shot requires observable acceptance criteria")
            for criterion in criteria:
                identifier(criterion)
    if ready:
        require(bool(paragraphs) and bool(shots), "Complete script, storyboards and Shots before story generation")
        require(covered == set(paragraphs), "Selected Shots must cover all active script paragraphs")
        require(all(boards[key]["paragraphIds"] for key in assigned), "Selected storyboards need script links")
        if node_id is not None:
            require(any(node_id in s["nodeIds"] for s in shots), "Story video unit must be linked to a Shot")


def validate_film(document: Record) -> Record:
    """Validate story, timeline and export associations."""
    story = document.get("story", {})
    require(isinstance(story, dict), "story must be an object")
    if story:
        require(isinstance(story.get("synopsis"), str) and bool(story["synopsis"].strip()), "story requires synopsis")
        require(number(story.get("targetDuration"), 0.001), "story requires positive targetDuration")
    shots = document.get("shots", [])
    require(isinstance(shots, list), "shots must be an ordered array")
    ids = set()
    for shot in shots:
        require(isinstance(shot, dict), "shot must be an object")
        shot_id = identifier(shot.get("id"))
        require(shot_id not in ids, "Duplicate shot ID")
        ids.add(shot_id)
        require(number(shot.get("duration"), 0.001), "shot requires positive estimated duration")
        require(isinstance(shot.get("nodeIds"), list), "shot requires generation nodeIds (may be empty while planning)")
        for node_id in id_list(shot["nodeIds"], "nodeIds"):
            require(
                node_id in document["nodes"] and document["nodes"][node_id]["kind"] == "video",
                "Shot generation node must be a video node",
            )
    validate_creation(document)
    timeline = document.get("timeline")
    if timeline is not None:
        require(isinstance(timeline, dict), "timeline must be an object")
        fps = timeline.get("fps")
        require(fps in (24, 25, 30, 60), "Unsupported timeline fps")
        require(timeline.get("resolution") in (720, 1080), "resolution must be 720 or 1080")
        require(timeline.get("aspect") in ("16:9", "9:16", "1:1"), "Unsupported aspect")
        clips = timeline.get("clips")
        require(isinstance(clips, list) and bool(clips), "timeline requires clips")
        clip_ids = set()
        by_id = {shot["id"]: shot for shot in shots}
        for clip in clips:
            require(isinstance(clip, dict), "clip must be an object")
            clip_id = identifier(clip.get("id"))
            require(clip_id not in clip_ids, "Duplicate clip ID")
            clip_ids.add(clip_id)
            require(clip.get("shotId") in by_id, "Clip must identify a storyboard shot")
            require(clip.get("nodeId") in by_id[clip["shotId"]]["nodeIds"], "Clip source must belong to its shot")
            clip_media(document, clip)
            require(number(clip.get("inPoint")) and number(clip.get("outPoint")), "Invalid trim range")
            require(clip["outPoint"] > clip["inPoint"], "Invalid trim range")
            require(
                math.floor((clip["outPoint"] - clip["inPoint"]) * fps + 1e-6) >= 1, "Clip is shorter than one frame"
            )
            require(isinstance(clip.get("muted", True), bool), "muted must be boolean")
        timeline_layout(clips, fps)
    if timeline is not None:
        validate_composition(timeline)
    exports = document.get("exports", {})
    require(isinstance(exports, dict), "exports must be an object")
    for export_id, record in exports.items():
        identifier(export_id)
        require(isinstance(record, dict) and isinstance(record.get("snapshot"), dict), "Export requires snapshot")
        media(record.get("output"))
    return document


def validate_composition(timeline: Record) -> None:
    config = timeline.get("composition")
    if config is None:
        return
    require(isinstance(config, dict), "composition must be an object")
    require(not (set(config) - {"music", "captions", "endCard", "fontPath"}), "Unsupported composition field")
    fps = timeline["fps"]
    duration = timeline_layout(timeline["clips"], fps)["duration"]
    ending = config.get("endCard")

    def text(value):
        return isinstance(value, str) and bool(value.strip()) and len(value) <= 2000

    if ending is not None:
        require(isinstance(ending, dict) and not (set(ending) - {"text", "duration"}), "Invalid endCard")
        require(text(ending.get("text")), "endCard requires text")
        require(number(ending.get("duration")) and 1 / fps <= ending["duration"] <= 30, "Invalid endCard duration")
        duration += math.floor(ending["duration"] * fps + 1e-6) / fps
    captions = config.get("captions", [])
    require(isinstance(captions, list) and len(captions) <= 100, "Use at most 100 captions")
    for caption in captions:
        require(isinstance(caption, dict) and not (set(caption) - {"text", "start", "end"}), "Invalid caption")
        require(text(caption.get("text")), "Caption requires text")
        require(
            number(caption.get("start"))
            and number(caption.get("end"))
            and 0 <= caption["start"] < caption["end"] <= duration,
            "Caption outside final timeline",
        )
    if captions or ending:
        require(text(config.get("fontPath")), "Set fontPath to an installed font supporting the requested language")
    music = config.get("music")
    if music is not None:
        require(isinstance(music, dict) and not (set(music) - {"path", "volume", "inPoint", "loop"}), "Invalid music")
        require(text(music.get("path")), "Music requires a durable local path")
        require(number(music.get("volume", 0.25)) and 0 <= music.get("volume", 0.25) <= 2, "Invalid music volume")
        require(number(music.get("inPoint", 0)), "Invalid music inPoint")
        require(isinstance(music.get("loop", False), bool), "music loop must be explicit boolean")


def _validate_runs(nodes: dict[str, Record], runs: dict[str, Record]) -> None:
    """Validate run identities, snapshots and outputs."""
    for run_id, run in runs.items():
        identifier(run_id)
        require(isinstance(run, dict), "run must be an object")
        require(run.get("nodeId") in nodes, "Run node does not exist")
        require(run.get("status") in STATUSES, "Invalid run status")
        require(isinstance(run.get("snapshot"), dict), "Run requires immutable input snapshot")
        outputs = run.get("outputs", [])
        require(isinstance(outputs, list), "outputs must be an array")
        for output in outputs:
            media(output)
        require(len({o["id"] for o in outputs}) == len(outputs), "Duplicate output ID")
        if run["status"] == "success":
            require(bool(outputs), "Success requires outputs")


def validate(document: Record) -> Record:
    """Validate current project records without migrating historical data."""
    require(isinstance(document, dict), "Project must be an object")
    require(document.get("schemaVersion") in (1, 2), "Unsupported schemaVersion")
    require(
        isinstance(document.get("revision"), int)
        and not isinstance(document["revision"], bool)
        and document["revision"] >= 0,
        "Invalid revision",
    )
    nodes, runs = document.get("nodes"), document.get("runs")
    require(isinstance(nodes, dict) and isinstance(runs, dict), "nodes and runs must be objects")
    for node_id, node in nodes.items():
        identifier(node_id)
        require(isinstance(node, dict) and node.get("kind") in KINDS, "Invalid node")
        require(isinstance(node.get("prompt", ""), str), "prompt must be a string")
        require(isinstance(node.get("parameters", {}), dict), "parameters must be an object")
        require(isinstance(node.get("references", []), list), "references must be an array")
        if node.get("media"):
            media(node["media"])
        for ref in node.get("references", []):
            require(isinstance(ref, dict), "reference must be an object")
            require(ref.get("nodeId") in nodes and ref["nodeId"] != node_id, "Missing or self reference")
            identifier(ref.get("role"))
        adopted = node.get("adoptedRunId")
        if adopted:
            require(adopted in runs and runs[adopted].get("nodeId") == node_id, "Invalid adopted run")
            require(runs[adopted].get("status") == "success", "Only successful runs can be adopted")
            require(
                any(o["id"] == node.get("adoptedOutputId") for o in runs[adopted]["outputs"]), "Invalid adopted output"
            )
    visiting, visited = set(), set()

    def visit(node_id: str) -> None:
        require(node_id not in visiting, "Reference cycle")
        if node_id in visited:
            return
        visiting.add(node_id)
        for ref in nodes[node_id].get("references", []):
            visit(ref["nodeId"])
        visiting.remove(node_id)
        visited.add(node_id)

    for node_id in nodes:
        visit(node_id)
    _validate_runs(nodes, runs)
    rounds, reports = document.get("rounds", {}), document.get("reports", {})
    require(isinstance(rounds, dict) and isinstance(reports, dict), "rounds and reports must be objects")
    for round_id, record in rounds.items():
        identifier(round_id)
        require(isinstance(record, dict) and isinstance(record.get("plan"), dict), "Round requires plan")
        require(
            isinstance(record.get("snapshot"), dict) and isinstance(record.get("nodes"), dict),
            "Round requires immutable snapshots",
        )
    for run in runs.values():
        if "roundId" in run:
            require(run["roundId"] in rounds, "Run round does not exist")
    for report_id, report in reports.items():
        identifier(report_id)
        validate_report_scope(document, report)
        require(isinstance(report.get("snapshot"), dict), "Report requires immutable snapshot")
        text_field(report, "path")
        text_field(report, "sha256")
    return validate_film(document)


def resolve_references(document: Record, node: Record) -> list[Record]:
    """Snapshot supplied or adopted inputs for an actual run."""
    resolved = []
    for ref in node.get("references", []):
        source = document["nodes"][ref["nodeId"]]
        value = copy.deepcopy(ref)
        if source["kind"] == "text":
            value["text"] = source.get("prompt", "")
        elif source.get("adoptedRunId"):
            run = document["runs"][source["adoptedRunId"]]
            value["runId"] = source["adoptedRunId"]
            value["media"] = copy.deepcopy(next(o for o in run["outputs"] if o["id"] == source["adoptedOutputId"]))
        else:
            require(bool(source.get("media")), f"Reference {ref['nodeId']} has no adopted result or supplied media")
            value["media"] = copy.deepcopy(source["media"])
        resolved.append(value)
    return resolved


def passed_review(document: Record, run_id: str, output_id: str) -> bool:
    """Return whether the latest assessment of an output passed."""
    # Latest recorded assessment wins; never infer acceptance from provider success.
    verdict = None
    for report in document.get("reports", {}).values():
        for result in report.get("results", []):
            if result["runId"] == run_id and result["outputId"] == output_id:
                verdict = result["verdict"]
    return verdict == "pass"


def validate_round_mode(document: Record, plan: Record) -> None:
    """Check current structural constraints, without freezing the creative plan."""
    units = plan["units"]
    videos = [key for key in units if document["nodes"][key]["kind"] == "video"]
    if videos and document.get("shots"):
        validate_creation(document, ready=True)
    if plan["mode"] == "whole":
        require(
            number(document.get("story", {}).get("targetDuration"), 0.001)
            and document["story"]["targetDuration"] <= 30,
            "Whole path requires target duration <= 30",
        )
        require(len(videos) == 1, "Whole path requires one new video unit")
        require(
            all(videos[0] in shot["nodeIds"] for shot in document.get("shots", [])),
            "Whole video unit must cover all selected Shots",
        )


def plan_round(document: Record, request: Record) -> None:
    """Append an authorized execution plan and its original snapshots."""
    round_id = identifier(request["roundId"])
    rounds = document.setdefault("rounds", {})
    require(round_id not in rounds, "Round already exists; preserve its plan")
    plan = copy.deepcopy(request["plan"])
    require(plan.get("mode") in {"whole", "split"}, "mode must be whole or split")
    for key in ("goal", "reason", "capabilityEvidence", "providerRetryPolicy"):
        text_field(plan, key)
    units = plan.get("units")
    require(isinstance(units, dict) and bool(units), "Round requires new-generation units")
    for node_id, limit in units.items():
        require(node_id in document["nodes"] and document["nodes"][node_id]["kind"] != "text", "Invalid round unit")
        require(isinstance(limit, int) and not isinstance(limit, bool) and limit >= 1, "Invalid run allowance")
    if rounds or any(limit > 1 for limit in units.values()):
        text_field(plan, "authorization")
    validate_round_mode(document, plan)
    rounds[round_id] = {
        "plan": plan,
        "sourceRevision": document["revision"],
        "snapshot": creative_snapshot(document),
        "nodes": {key: copy.deepcopy(document["nodes"][key]) for key in units},
    }


def check_round_start(document: Record, request: Record, node: Record) -> None:
    """Enforce round scope, allowance, closure and dependency gates."""
    if not document.get("rounds"):
        require("roundId" not in request, "Unknown round")
        return
    round_id = request.get("roundId")
    require(round_id in document["rounds"], "start_run requires a planned roundId")
    record = document["rounds"][round_id]
    require(
        not any(r.get("roundId") == round_id and r.get("final") for r in document.get("reports", {}).values()),
        "Round is closed by its final report; further generation requires a user-authorized new round",
    )
    node_id = request["nodeId"]
    require(node_id in record["plan"]["units"], "Unit outside round scope")
    relevant = [r for r in document["runs"].values() if r["nodeId"] == node_id]
    require(
        not any(r["status"] in {"planned", "running", "unknown"} for r in relevant),
        "Unresolved submission: recover existing task, do not resubmit",
    )
    require(
        sum(r.get("roundId") == round_id for r in relevant) < record["plan"]["units"][node_id],
        "Round allowance exhausted; no automatic candidate or retry",
    )
    # Round snapshots are historical plans; each run pins current inputs independently.
    validate_round_mode(document, record["plan"])
    for ref in node.get("references", []):
        source = document["nodes"][ref["nodeId"]]
        if source["kind"] == "text":
            continue
        run_id, output_id = source.get("adoptedRunId"), source.get("adoptedOutputId")
        if run_id:
            require(passed_review(document, run_id, output_id), "Dependency paused: adopted input lacks passing review")
        else:
            require(bool(source.get("media")), "Dependency paused: input is not reviewed and adopted")


def validate_report_scope(document: Record, report: Record) -> None:
    """Reports assess a generation round or already registered exports."""
    require(isinstance(report, dict), "Report must be an object")
    export_ids = report.get("exportIds", [])
    require(isinstance(export_ids, list), "report.exportIds must be an array")
    for export_id in export_ids:
        require(isinstance(export_id, str) and export_id in document.get("exports", {}), "Unknown report export")
    if "roundId" in report:
        require(
            isinstance(report["roundId"], str) and report["roundId"] in document.get("rounds", {}),
            "report.roundId must identify an existing round (inside report, not at request root)",
        )
    else:
        require(bool(export_ids), "Report requires an existing roundId or non-empty exportIds")
        require(
            report.get("results") == [],
            "Export-only report requires results: []; assess content in checks/findings/unverified",
        )
        require(
            report.get("paused") == {},
            "Export-only report requires paused: {}; no generation round is being assessed",
        )


def record_report(document: Record, request: Record) -> None:
    """Append an assessment with immutable related project snapshots."""
    report_id = identifier(request["reportId"])
    reports = document.setdefault("reports", {})
    require(report_id not in reports, "Report already exists; use a new report ID")
    report = copy.deepcopy(request["report"])
    require(
        not any(r["path"] == report["path"] for r in reports.values()),
        "Use a separate document path for each immutable report",
    )
    round_id = report.get("roundId")
    validate_report_scope(document, report)
    require(isinstance(report.get("final"), bool), "Report requires final boolean")
    for key in ("checks", "unverified", "findings", "recommendations"):
        require(isinstance(report.get(key), list), f"Report requires {key} array")
    results = report.get("results")
    require(isinstance(results, list), "Report requires results array")
    for result in results:
        run = document["runs"].get(result.get("runId"), {})
        require(any(o["id"] == result.get("outputId") for o in run.get("outputs", [])), "Unknown assessed output")
        require(result.get("verdict") in {"pass", "fail", "unverified"}, "Invalid assessment verdict")
        require(result["verdict"] != "pass" or run.get("status") == "success", "Passing result requires success")
        require(bool(report["checks"]) or result["verdict"] != "pass", "Passing assessment needs actual checks")
    paused = report.get("paused")
    require(isinstance(paused, dict), "Report requires paused unit/reason map")
    for node_id, reason in paused.items():
        require(node_id in document["rounds"][round_id]["plan"]["units"], "Unknown paused unit")
        identifier(reason)
    report["sourceRevision"] = document["revision"]
    report["snapshot"] = {
        "round": copy.deepcopy(document["rounds"][round_id]) if round_id is not None else None,
        "runs": {
            key: copy.deepcopy(value)
            for key, value in document["runs"].items()
            if (round_id is not None and value.get("roundId") == round_id) or any(r["runId"] == key for r in results)
        },
        "adoptions": {
            key: {"runId": value["adoptedRunId"], "outputId": value["adoptedOutputId"]}
            for key, value in document["nodes"].items()
            if value.get("adoptedRunId")
        },
        "timeline": copy.deepcopy(document.get("timeline")),
        "exports": {key: copy.deepcopy(document["exports"][key]) for key in report.get("exportIds", [])},
    }
    executed = {r["nodeId"] for r in report["snapshot"]["runs"].values() if r.get("roundId") == round_id}
    units = document["rounds"][round_id]["plan"]["units"] if round_id is not None else {}
    report["unexecuted"] = [key for key in units if key not in executed]
    reports[report_id] = report


def _patch_timeline_clips(document: Record, request: Record) -> None:
    """Patch explicitly named clips without replacing unrelated entries."""
    clips = {clip["id"]: clip for clip in document.get("timeline", {}).get("clips", [])}
    updates = request["updates"]
    require(isinstance(updates, dict) and bool(updates), "updates requires clip IDs")
    allowed = {"muted", "inPoint", "outPoint", "transitionFrames", "shotId", "nodeId", "runId", "outputId"}
    for clip_id, patch in updates.items():
        require(clip_id in clips, "Unknown clip ID; query clips first")
        require(isinstance(patch, dict) and bool(patch) and set(patch) <= allowed, "Invalid clip patch fields")
        clips[clip_id].update(copy.deepcopy(patch))


def _patch_creation(document: Record, request: Record) -> None:
    """Patch named creative records, preserving v2 history without upgrading legacy projects."""
    collection = request["entity"]
    allowed = {
        "paragraphs": {"text", "title", "notes"},
        "storyboards": {
            "description",
            "paragraphIds",
            "subject",
            "composition",
            "state",
            "imageNodeId",
            "requiredState",
            "freedom",
            "notes",
            "planId",
        },
        "shots": {
            "description",
            "title",
            "intent",
            "action",
            "camera",
            "duration",
            "startState",
            "endState",
            "sound",
            "nodeIds",
            "storyboardIds",
            "acceptance",
            "notes",
        },
    }
    require(collection in allowed, "patch_creation supports paragraphs, storyboards or shots")
    field = "script" if collection == "paragraphs" else collection
    section = copy.deepcopy(document.get(field, {} if field == "script" else []))
    records = section.get("paragraphs", []) if field == "script" else section
    by_id = {record["id"]: record for record in records}
    updates = request["updates"]
    require(isinstance(updates, dict) and bool(updates), "updates requires entity IDs")
    for entity_id, patch in updates.items():
        require(entity_id in by_id, "Unknown entity ID; query selected entities first")
        require(
            isinstance(patch, dict) and bool(patch) and set(patch) <= allowed[collection],
            "Invalid creative patch fields",
        )
        by_id[entity_id].update(copy.deepcopy(patch))
    if document["schemaVersion"] == 1:
        # Editing existing metadata is not an opt-in to the v2 planning contract.
        document[field] = section
    else:
        _set_creation(document, {"creation": {field: section}})


def _set_creation(document: Record, request: Record) -> None:
    """Save creative fields and preserve the previous creative snapshot."""
    fields = request["creation"]
    require(isinstance(fields, dict) and bool(fields), "creation must be a non-empty object")
    require(set(fields) <= set(CREATIVE_FIELDS), "Unknown creation fields")
    previous = creative_snapshot(document)
    if previous:
        document.setdefault("creationHistory", []).append(
            {"sourceRevision": document["revision"], "snapshot": previous}
        )
    document.update(copy.deepcopy(fields))
    document["schemaVersion"] = 2


def _set_fields(document: Record, request: Record) -> None:
    """Replace one timeline or legacy creative collection."""
    field = request["operation"].removeprefix("set_")
    if field in CREATIVE_FIELDS and document.get("schemaVersion") == 2:
        previous = creative_snapshot(document)
        if previous:
            document.setdefault("creationHistory", []).append(
                {"sourceRevision": document["revision"], "snapshot": previous}
            )
    document[field] = copy.deepcopy(request[field])
    if field == "timeline":
        # New timelines retain source sound. Do not reinterpret legacy reads or exports.
        timeline = document[field]
        require(isinstance(timeline, dict), "timeline must be an object")
        clips = timeline.get("clips")
        require(isinstance(clips, list) and bool(clips), "timeline requires clips")
        for clip in clips:
            require(isinstance(clip, dict), "clip must be an object")
            clip.setdefault("muted", False)


def _record_export(document: Record, request: Record) -> None:
    """Append a uniquely identified export without replacing past exports."""
    export_id = identifier(request["exportId"])
    exports = document.setdefault("exports", {})
    require(export_id not in exports, "Export already exists; use a new export ID")
    record = request["record"]
    require(isinstance(record, dict), "Export requires a record object")
    # Successful historical render receipts have no top-level status.
    require(record.get("status", "success") == "success", "Cannot register an incomplete or failed export")
    output = record.get("output")
    require(isinstance(output, dict) and output.get("id") == export_id, "Export ID does not match receipt output")
    exports[export_id] = copy.deepcopy(record)


def _put_nodes(document: Record, request: Record) -> None:
    """Patch node metadata while keeping existing node identities."""
    updates = request["nodes"]
    require(isinstance(updates, dict) and bool(updates), "nodes must be a non-empty object")
    for node_id, fields in updates.items():
        require(isinstance(fields, dict), "node fields must be an object")
        allowed = {"kind", "title", "prompt", "parameters", "references", "media", "notes"}
        require(set(fields) <= allowed, "Unknown node fields; use adopt to select results")
        old = document["nodes"].get(node_id, {})
        if old and "kind" in fields:
            require(old["kind"] == fields["kind"], "Changing node kind requires a new node ID")
        document["nodes"][node_id] = {**old, **copy.deepcopy(fields)}


def _start_run(document: Record, request: Record) -> None:
    """Register planned execution with current inputs and resolved references."""
    node_id, run_id = request["nodeId"], identifier(request["runId"])
    require(run_id not in document["runs"], "Run already exists; do not resubmit")
    node = document["nodes"][node_id]
    require(node["kind"] != "text", "Text nodes do not require generation")
    if document["schemaVersion"] == 2 and node["kind"] == "video" and any(document.get(key) for key in CREATIVE_FIELDS):
        validate_creation(document, ready=True, node_id=node_id)
    check_round_start(document, request, node)
    snapshot = {
        "node": copy.deepcopy(node),
        "story": copy.deepcopy(document.get("story", {})),
        "shots": copy.deepcopy([s for s in document.get("shots", []) if node_id in s["nodeIds"]]),
        "references": resolve_references(document, node),
        "skill": identifier(request.get("skill")),
        "request": copy.deepcopy(request["request"]),
    }
    snapshot.update({key: copy.deepcopy(document[key]) for key in ("script", "storyboards") if key in document})
    require(isinstance(snapshot["request"], dict), "request must be the actual provider Skill input object")
    document["runs"][run_id] = {"nodeId": node_id, "status": "planned", "snapshot": snapshot, "outputs": []}
    if "roundId" in request:
        document["runs"][run_id]["roundId"] = request["roundId"]


def _record_run(document: Record, request: Record) -> None:
    """Append observed execution evidence without rewriting successful outputs."""
    run = document["runs"][request["runId"]]
    status = request["status"]
    require(status in STATUSES - {"planned"}, "Invalid observed status")
    transitions = {
        "planned": {"running", "unknown", "failed", "success"},
        "running": {"running", "unknown", "failed", "success"},
        "unknown": {"running", "unknown", "failed", "success"},
        "failed": {"failed"},
        "success": {"success"},
    }
    require(status in transitions[run["status"]], "Terminal run cannot restart; create a new run for regeneration")
    evidence = request.get("evidence")
    require(isinstance(evidence, dict) and bool(evidence), "Attach observed tool result or event as evidence")
    task_id = request.get("taskId")
    if task_id:
        require(
            not run.get("taskId") or run["taskId"] == task_id,
            "Task ID is immutable; record provider-internal retry IDs in evidence without changing taskId",
        )
        run["taskId"] = identifier(task_id)
    outputs = copy.deepcopy(request.get("outputs", run["outputs"]))
    if run["status"] == "success":
        require(outputs == run["outputs"], "Completed outputs are immutable")
    run.update(status=status, outputs=outputs)
    run.setdefault("observations", []).append(copy.deepcopy(evidence))
    if "error" in request:
        run["error"] = request["error"]


def _adopt(document: Record, request: Record) -> None:
    """Select a successful candidate subject to applicable acceptance gates."""
    run_id = request["runId"]
    run = document["runs"][run_id]
    require(run["status"] == "success", "Only successful results can be adopted")
    if run.get("roundId"):
        require(passed_review(document, run_id, request["outputId"]), "Adoption requires passing review")
    node = document["nodes"][run["nodeId"]]
    node.update(adoptedRunId=run_id, adoptedOutputId=request["outputId"])


def apply(document: Record, request: Record) -> Record:
    """Apply one validated business operation while holding the project lock."""
    handlers = {
        "patch_timeline_clips": _patch_timeline_clips,
        "patch_creation": _patch_creation,
        "plan_round": plan_round,
        "record_report": record_report,
        "set_creation": _set_creation,
        "set_story": _set_fields,
        "set_shots": _set_fields,
        "set_timeline": _set_fields,
        "record_export": _record_export,
        "put_nodes": _put_nodes,
        "start_run": _start_run,
        "record_run": _record_run,
        "adopt": _adopt,
    }
    operation = request["operation"]
    require(operation in handlers, f"Unknown operation: {operation}")
    handlers[operation](document, request)
    document["revision"] += 1
    return validate(document)


def execute(path: str | Path, request: Record) -> Record:
    """Trusted in-process API: return the complete document, never print it. CLI uses agent_response."""
    path = Path(path).expanduser().resolve()
    operation = request.get("operation", "read")
    require(
        operation
        in {
            "init",
            "plan_round",
            "record_report",
            "read",
            "summary",
            "query",
            "patch_timeline_clips",
            "patch_creation",
            "validate",
            "validate_plan",
            "set_creation",
            "put_nodes",
            "start_run",
            "record_run",
            "adopt",
            "set_story",
            "set_shots",
            "set_timeline",
            "record_export",
        },
        "Unknown operation",
    )
    if operation in {"read", "summary", "query", "validate", "validate_plan"}:
        document = validate(json.loads(path.read_text(encoding="utf-8")))
        if operation == "validate_plan":
            validate_creation(document, ready=True)
        return document
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.with_suffix(path.suffix + ".lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        if operation == "init":
            require(not path.exists(), "Project already exists; query its summary instead")
            document = {
                "schemaVersion": 2,
                "revision": 0,
                "title": request.get("title", "Video project"),
                "nodes": {},
                "runs": {},
            }
        else:
            document = validate(json.loads(path.read_text(encoding="utf-8")))
            revision = request.get("expectedRevision")
            require(
                isinstance(revision, int) and not isinstance(revision, bool) and revision == document["revision"],
                "Revision conflict; query summary and affected IDs, then reapply only the intended operation",
            )
            if operation == "record_export" and "receiptPath" in request:
                request = copy.deepcopy(request)
                receipt_path = Path(request["receiptPath"]).expanduser()
                if not receipt_path.is_absolute():
                    receipt_path = path.parent / receipt_path
                request["record"] = json.loads(receipt_path.read_text(encoding="utf-8"))
            if operation == "record_report":
                request = copy.deepcopy(request)
                report_path = Path(request["report"]["path"]).expanduser()
                if not report_path.is_absolute():
                    report_path = path.parent / report_path
                report_path = report_path.resolve()
                content = report_path.read_bytes()
                require(bool(content.strip()), "Report document must not be empty")
                request["report"]["path"] = str(report_path)
                request["report"]["sha256"] = hashlib.sha256(content).hexdigest()
            document = apply(document, request)
        temporary = None
        try:
            with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", dir=path.parent, delete=False) as stream:
                temporary = stream.name
                json.dump(document, stream, ensure_ascii=False, indent=2, allow_nan=False)
                stream.write("\n")
                stream.flush()
                os.fsync(stream.fileno())
            os.replace(temporary, path)
        finally:
            if temporary and os.path.exists(temporary):
                os.unlink(temporary)
        return document


# Agent-facing projection. The full persistence document stays inside this process.
QUERY_DEFAULTS = {
    "paragraphs": ("text", "title", "scriptId"),
    "storyboards": ("paragraphIds", "description", "subject", "composition", "state", "imageNodeId"),
    "shots": ("title", "duration", "storyboardIds", "nodeIds", "description", "intent"),
    "nodes": ("kind", "title", "references", "adoptedRunId", "adoptedOutputId", "media.id", "media.kind"),
    "runs": ("nodeId", "roundId", "status", "taskId", "outputs"),
    "adoptions": ("nodeId", "runId", "outputId"),
    "clips": ("shotId", "nodeId", "runId", "outputId", "inPoint", "outPoint", "muted", "transitionFrames"),
    "timeline": ("fps", "resolution", "aspect", "composition"),
    "exports": ("output.id", "output.path", "output.url", "output.duration", "snapshot.sourceRevision", "delivery"),
    "receipt": (
        "status",
        "error",
        "output.id",
        "output.path",
        "output.duration",
        "snapshot.sourceRevision",
        "delivery",
    ),
    "rounds": ("plan.mode", "plan.goal", "plan.units", "sourceRevision"),
    "reports": ("roundId", "exportIds", "path", "final", "results", "paused", "unexecuted"),
    "history": ("sourceRevision",),
    "story": ("synopsis", "targetDuration"),
    "script": ("id", "version"),
}


def json_bytes(value: Any) -> int:
    """Measure UTF-8 JSON output size."""
    return len(json.dumps(value, ensure_ascii=False).encode("utf-8"))


def field_value(record: Any, path: str) -> tuple[Any, bool]:
    """Resolve a dotted field path without expanding unrelated data."""
    value = record
    for part in path.split("."):
        if isinstance(value, dict) and part in value:
            value = value[part]
        elif isinstance(value, list) and part.isdigit() and int(part) < len(value):
            value = value[int(part)]
        else:
            return None, False
    return value, True


def query_records(document: Record, entity: str, request: Record, project_path: str | Path) -> list[tuple[str, Record]]:
    """Select an entity collection for bounded Agent queries."""
    require(
        entity in QUERY_DEFAULTS,
        'Unknown query entity; for summary send {"operation":"summary"}. Valid entities: '
        + ", ".join(sorted(QUERY_DEFAULTS)),
    )
    if entity == "paragraphs":
        return [
            (r["id"], {**r, "scriptId": document["script"].get("id")})
            for r in document.get("script", {}).get("paragraphs", [])
        ]
    if entity in {"storyboards", "shots"}:
        return [(r["id"], r) for r in document.get(entity, [])]
    if entity == "clips":
        return [(r["id"], r) for r in document.get("timeline", {}).get("clips", [])]
    if entity == "adoptions":
        return [
            (key, {"nodeId": key, "runId": node["adoptedRunId"], "outputId": node["adoptedOutputId"]})
            for key, node in document["nodes"].items()
            if node.get("adoptedRunId")
        ]
    if entity == "history":
        return [(str(r["sourceRevision"]), r) for r in document.get("creationHistory", [])]
    if entity in {"story", "script", "timeline"}:
        return [(document[entity].get("id", entity), document[entity])] if entity in document else []
    if entity == "receipt":
        path = Path(request["receiptPath"]).expanduser()
        if not path.is_absolute():
            path = Path(project_path).resolve().parent / path
        return [("receipt", json.loads(path.read_text(encoding="utf-8")))]
    return list(document.get(entity, {}).items())


def summary(document: Record) -> Record:
    """Summarize recorded facts separately from inferred project status."""
    counts = {
        entity: len(query_records(document, entity, {}, "."))
        for entity in QUERY_DEFAULTS
        if entity not in {"receipt", "story", "script", "timeline"}
    }
    statuses = {status: sum(r["status"] == status for r in document["runs"].values()) for status in sorted(STATUSES)}
    exports = document.get("exports", {})
    latest_export = next(reversed(exports), None)
    latest_round = next(reversed(document.get("rounds", {})), None)
    round_reports = [
        (key, value)
        for key, value in document.get("reports", {}).items()
        if latest_round is not None and value.get("roundId") == latest_round
    ]
    latest_report_id, latest_report = round_reports[-1] if round_reports else (None, {})
    export_reports = [
        (key, value)
        for key, value in document.get("reports", {}).items()
        if latest_export in value.get("exportIds", [])
    ]
    export_report_id, export_report = export_reports[-1] if export_reports else (None, {})
    report_issues = {
        "pausedUnits": len(latest_report.get("paused", {})),
        "failedResults": sum(r.get("verdict") == "fail" for r in latest_report.get("results", [])),
        "unverifiedResults": sum(r.get("verdict") == "unverified" for r in latest_report.get("results", [])),
    }
    unresolved = sum(statuses[key] for key in ("planned", "running", "unknown"))
    stage = (
        "unresolved_runs"
        if unresolved
        else "exports_recorded"
        if exports
        else "results_recorded"
        if statuses["success"]
        else "planning"
    )
    if report_issues["pausedUnits"]:
        stage = "dependencies_paused"
    return {
        "recorded": {
            "schemaVersion": document["schemaVersion"],
            "counts": counts,
            "runStatuses": statuses,
            "explicitCurrentExportId": None,
            "latestRoundReport": {"id": latest_report_id, "final": latest_report.get("final")},
            "latestExportReport": {"id": export_report_id, "final": export_report.get("final")},
        },
        "derived": {
            "stage": stage,
            "latestRecordedExportId": latest_export,
            "latestRoundId": latest_round,
            "issues": {
                "unresolvedRuns": unresolved,
                "failedRuns": statuses["failed"],
                "latestRoundReport": report_issues,
            },
            "note": "Stage is heuristic, not acceptance. Latest IDs use stored insertion order; no active-export pointer exists.",
        },
        "next": "query entity + id/where/fields; runs status filters inspect issues; exports/reports inspect delivery",
    }


def _project_query_item(entity: str, key: str, record: Any, fields: list[str] | None, request: Record) -> Record:
    """Project one item and disclose fields omitted by the size limit."""
    item = {"id": key}
    omitted = []
    if fields is None:
        if json_bytes(record) <= 3000:
            item["value"] = record
        else:
            omitted.append({"field": request["field"] + "." + str(key), "bytes": json_bytes(record)})
    else:
        for field in fields:
            value, found = field_value(record, field)
            if not found:
                continue
            if entity == "runs" and field == "outputs" and "fields" not in request:
                value = [{k: o[k] for k in ("id", "kind") if k in o} for o in value]
            # Requested large fields are not silently dumped; drill into exact subfields or text ranges.
            if json_bytes(value) > 3000:
                omitted.append({"field": field, "bytes": json_bytes(value)})
            else:
                item[field] = value
        hidden = [k for k in record if k != "id" and k not in fields and not any(f.startswith(k + ".") for f in fields)]
        if hidden:
            item["unselectedFields"] = hidden[:20]
            item["unselectedFieldCount"] = len(hidden)
    if omitted:
        item["omittedFields"] = omitted
        item[
            "getMore"
        ] = "query same entity/id with field (dotted path); containers paginate; text uses textOffset/textLimit"
    return item


def query(document: Record, request: Record, project_path: str | Path) -> Record:
    """Return bounded projections with revision-bound pagination cursors."""
    entity = request.get("entity", "nodes")
    records = query_records(document, entity, request, project_path)
    if "id" in request:
        records = [(key, value) for key, value in records if key == request["id"]]
    where = request.get("where", {})
    require(isinstance(where, dict), "where must be an object of exact field matches")
    records = [
        (key, value)
        for key, value in records
        if all(field_value(value, field) == (expected, True) for field, expected in where.items())
    ]
    limit = request.get("limit", 10)
    require(isinstance(limit, int) and not isinstance(limit, bool) and 1 <= limit <= 50, "limit must be 1..50")
    offset = 0
    signature = hashlib.sha256(
        json.dumps({k: v for k, v in request.items() if k not in {"cursor", "operation"}}, sort_keys=True).encode()
    ).hexdigest()[:16]
    if request.get("cursor"):
        parts = str(request["cursor"]).split(":")
        require(
            len(parts) == 3 and parts[0] == str(document["revision"]) and parts[1] == signature,
            "Cursor is stale or query changed; restart this query at latest revision",
        )
        require(parts[2].isdigit(), "Invalid cursor offset")
        offset = int(parts[2])
    result = {"entity": entity, "total": len(records), "items": [], "nextCursor": None}
    fields = request.get("fields", list(QUERY_DEFAULTS[entity]))
    require(
        isinstance(fields, list) and 1 <= len(fields) <= 30 and all(isinstance(f, str) for f in fields),
        "fields must be 1..30 field names or dotted paths",
    )
    result["selectedFields"] = fields
    result[
        "projectionNote"
    ] = "Only selected fields are returned; default run outputs include id/kind only. Use explicit fields or field drill-down for other data."
    if "field" in request:
        identifier(request["field"])
        require("id" in request, "Explicit field drill-down requires entity id")
        if not records:
            return result
        value, found = field_value(records[0][1], request["field"])
        require(found, "Field not found")
        if isinstance(value, str):
            start = request.get("textOffset", 0)
            size = request.get("textLimit", 1000)
            require(
                isinstance(start, int) and start >= 0 and isinstance(size, int) and 1 <= size <= 2000,
                "Invalid text range; textLimit must be 1..2000",
            )
            return {
                "entity": entity,
                "id": request["id"],
                "field": request["field"],
                "value": value[start : start + size],
                "totalChars": len(value),
                "nextTextOffset": start + size if start + size < len(value) else None,
            }
        if isinstance(value, (list, dict)):
            records = list(value.items()) if isinstance(value, dict) else [(str(i), v) for i, v in enumerate(value)]
            result["total"] = len(records)
            fields = None
        else:
            return {"entity": entity, "id": request["id"], "field": request["field"], "value": value}
    for key, record in records[offset : offset + limit]:
        item = _project_query_item(entity, key, record, fields, request)
        if json_bytes({**result, "items": result["items"] + [item]}) > 12000:
            require(
                bool(result["items"]), "Selected item exceeds output budget; choose fewer fields or narrower field path"
            )
            break
        result["items"].append(item)
    following = offset + len(result["items"])
    if following < len(records):
        result["nextCursor"] = f"{document['revision']}:{signature}:{following}"
    return result


def agent_response(document: Record, request: Record, project_path: str | Path, full: bool = False) -> Record:
    """Build a compact Agent response or an explicitly requested full export."""
    result = {"status": "success", "revision": document["revision"], "projectPath": str(Path(project_path).resolve())}
    operation = request.get("operation", "read")
    if full:
        result["project"] = document
    elif operation in {"read", "summary"}:
        result["summary"] = summary(document)
    elif operation == "query":
        result["query"] = query(document, request, project_path)
    else:
        result["operation"] = operation
        affected = list(request.get("updates", request.get("nodes", {})))
        if not affected:
            sections = request.get("creation", request)
            for name in ("shots", "storyboards"):
                affected.extend(r["id"] for r in sections.get(name, []))
            affected.extend(r["id"] for r in sections.get("script", {}).get("paragraphs", []))
            affected.extend(r["id"] for r in sections.get("timeline", {}).get("clips", []))
        affected = list(dict.fromkeys(affected))
        result["affectedIds"] = affected[:50]
        result["affectedCount"] = len(affected)
        if len(affected) > 50:
            result["affectedIdsOmitted"] = len(affected) - 50
        for key in ("nodeId", "runId", "outputId", "exportId", "roundId", "reportId"):
            if key in request:
                result[key] = request[key]
    return result


def main() -> int:
    """Execute a JSON operation from stdin and print its response."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--project", required=True, help="Explicit project.json path; keep stable after changing cwd")
    parser.add_argument(
        "--full",
        action="store_true",
        help="Explicit full document output for backup/visualization/diagnosis only; normal reads are summaries",
    )
    args = parser.parse_args()
    request = {}
    try:
        request = json.load(sys.stdin)
        require(isinstance(request, dict), "stdin must be a JSON object")
        document = execute(args.project, request)
        result = agent_response(document, request, args.project, full=args.full)
        print(json.dumps(result, ensure_ascii=False))
        return 0
    except KeyError as exc:
        print(
            json.dumps(
                {
                    "status": "failed",
                    "error": f"Operation {request.get('operation', 'unknown')!r}: missing required field {exc.args[0]!r}",
                },
                ensure_ascii=False,
            )
        )
        return 1
    except (ValueError, TypeError, OSError, StopIteration) as exc:
        print(json.dumps({"status": "failed", "error": str(exc)}, ensure_ascii=False))
        return 1


if __name__ == "__main__":
    sys.exit(main())
