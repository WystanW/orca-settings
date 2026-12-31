#!/usr/bin/env python3
"""Orca 通用设置 / Bot 人设 同步脚本（白名单、不碰 CLI/Agent/Model/项目）。

用法:
  sync.py export [--dry-run]   本机 -> 仓库 (Bot: SOUL.md/avatar.png/bot.json[name]; 设置: settings/orca-settings.json; 插件: settings/plugins.json)
  sync.py apply  [--dry-run]   仓库 -> 本机 (仅覆盖已存在同名 Bot 的 SOUL.md/avatar.png；不写 bot.json、不写数据库；
                               并用 `orca plugin list` 检查缺失插件，打印精确安装命令，不自动安装)
设置项(settings/orca-settings.json)需在 Orca Settings 界面或由 Agent 逐项应用，脚本不直接写 Orca 数据库。
"""
import argparse, json, shutil, sqlite3, subprocess, sys, tempfile
from pathlib import Path

REPO = Path(__file__).resolve().parent
REPO_BOTS = REPO / "dot-orca" / "bots"
LOCAL_BOTS = Path.home() / ".orca" / "bots"
LOCAL_LOCK = Path.home() / "Library/Application Support/orca/plugins/plugins.lock.json"
CATALOGS = {"stablyai/orca-plugins": "official", "stablyai/orca-community-plugins": "community"}
LOCAL_DB = Path.home() / "Library/Application Support/orca/profiles/local-default/profile-state.db"
BOT_FILES = ["SOUL.md", "avatar.png"]  # 仅这些文件会被同步/覆盖

# 设置白名单：外观/字体/主题/界面与通用行为。不含路径、CLI/Agent/Model、代理、账号、遥测。
SETTINGS_WHITELIST = """theme pluginAppThemeLight pluginAppThemeDark pluginAppTheme editorThemeLight editorThemeDark
pluginIconTheme leftSidebarAppearanceMode leftSidebarTintColor leftSidebarTintOpacity uiLanguage appIcon appFontFamily
windowBackgroundBlur windowMaterial reduceVisualEffects terminalBackgroundOpacity showTitlebarAppName
editorAutoSave editorFormatOnSave editorInsertFinalNewline editorEndOfLine editorAutoSaveDelayMs editorMinimapEnabled
editorInlineBlame editorHighlightAmbiguousCharacters editorFontFamily editorWordWrap richMarkdownSpellcheckEnabled
markdownDefaultViewMode markdownReviewToolsEnabled editorPreviewTabsEnabled
terminalFontSize terminalFontFamily terminalFontWeight terminalFontWeightBold terminalLineHeight terminalScrollSensitivity
terminalFastScrollSensitivity terminalTuiScrollSensitivity terminalGpuAcceleration terminalLigatures terminalInlineImages
terminalCursorStyle terminalCursorBlink terminalThemeDark terminalThemeLight terminalUseSeparateLightTheme
terminalColorOverridesSplit terminalDividerColorDark terminalDividerColorLight terminalInactivePaneOpacity
terminalActivePaneOpacity terminalPaneOpacityTransitionMs terminalAnimateSplits terminalEqualizeSplits
terminalDividerThicknessPx terminalRightClickToPaste terminalMouseHideWhileTyping terminalFocusFollowsMouse
terminalScrollOnUserInput terminalClipboardOnSelect terminalCopyTrimsGutter terminalScrollbackRows terminalMacOptionAsAlt
terminalPluginPalettes terminalCustomThemes
rightSidebarOpenByDefault showGitIgnoredFiles sourceControlViewMode sourceControlGroupOrder
showTasksButton showAutomationsButton showArtifactsButton showSkillsButton showPluginsButton showMobileButton
showPinnedWorktreesInGroups compactWorktreeCards ctrlTabOrderMode confirmClosePinnedTab
diffDefaultView diffWordWrap diffShowWhitespace diffCollapseUnchangedRegions
openLinksInApp openLinksInAppPlacement terminalLinkClickBehavior""".split()


def read_local_settings():
    if not LOCAL_DB.exists():
        sys.exit(f"找不到 {LOCAL_DB}")
    with tempfile.TemporaryDirectory() as t:  # 只读副本，不触碰运行中的数据库
        for suf in ("", "-wal", "-shm"):
            p = Path(str(LOCAL_DB) + suf)
            if p.exists():
                shutil.copy(p, Path(t) / ("profile-state.db" + suf))
        c = sqlite3.connect(Path(t) / "profile-state.db")
        row = c.execute("select payload from profile_state_documents where domain='settings'").fetchone()
        c.close()
    return json.loads(row[0])


def local_bot_dirs():
    for d in sorted(LOCAL_BOTS.glob("*/bot.json")):
        yield d.parent, json.loads(d.read_text()).get("name")


def write(path, data, dry):
    print(("[dry-run] " if dry else "") + f"write {path.relative_to(REPO) if REPO in path.parents else path}")
    if not dry:
        path.parent.mkdir(parents=True, exist_ok=True)
        if isinstance(data, Path):
            shutil.copy(data, path)
        else:
            path.write_text(data)


def export_plugins(settings, dry):
    """只导出来自市场的插件（内置 bundled 随 Orca 自带）；仅 id/version/catalog/enabled，不含路径、哈希、commit。"""
    if not LOCAL_LOCK.exists():
        return
    disabled = set(settings.get("disabledPlugins", []))
    out = []
    for pid, v in sorted(json.loads(LOCAL_LOCK.read_text())["plugins"].items()):
        src = v["source"]
        if src.get("kind") != "marketplace":
            continue
        url = src["marketplace"]["url"].removesuffix(".git").split("github.com/")[-1]
        out.append({"id": pid, "version": v["version"], "catalog": CATALOGS.get(url, url), "enabled": pid not in disabled})
    write(REPO / "settings" / "plugins.json", json.dumps({"plugins": out}, ensure_ascii=False, indent=2) + "\n", dry)


def check_plugins():
    pj = REPO / "settings" / "plugins.json"
    if not pj.exists():
        return
    r = subprocess.run(["orca", "plugin", "list"], capture_output=True, text=True)
    if r.returncode != 0:
        print("无法运行 `orca plugin list`，请手动核对 settings/plugins.json")
        return
    have = {l.split()[0] for l in r.stdout.splitlines() if l.strip()}
    for p in json.loads(pj.read_text())["plugins"]:
        if p["id"] in have:
            print(f"plugin ok: {p['id']}")
        else:
            cat = f" --catalog {p['catalog']}" if p["catalog"] in ("official", "community") else ""
            print(f"plugin MISSING: {p['id']} -> 手动执行: orca plugin install {p['id']}{cat}  (按提示核对 fingerprint 后加 --approve)")


def export(dry):
    for d, name in local_bot_dirs():
        if not (d / "SOUL.md").exists():
            continue
        for f in BOT_FILES:
            if (d / f).exists():
                write(REPO_BOTS / d.name / f, d / f, dry)
        write(REPO_BOTS / d.name / "bot.json", json.dumps({"name": name}, ensure_ascii=False, indent=2) + "\n", dry)
    s = read_local_settings()
    out = {k: s[k] for k in SETTINGS_WHITELIST if k in s}
    write(REPO / "settings" / "orca-settings.json", json.dumps(out, ensure_ascii=False, indent=2) + "\n", dry)
    export_plugins(s, dry)


def apply(dry):
    local = {name: d for d, name in local_bot_dirs()}
    for rd in sorted(REPO_BOTS.glob("*/bot.json")):
        name = json.loads(rd.read_text())["name"]
        target = local.get(name)
        if not target:
            print(f"skip Bot '{name}': 目标机器没有同名 Bot（请先在 Orca 内创建，脚本不会创建/绑定 CLI）")
            continue
        for f in BOT_FILES:
            if (rd.parent / f).exists():
                write(target / f, rd.parent / f, dry)
    check_plugins()
    print("设置项请按 settings/orca-settings.json 在 Orca Settings 中应用（脚本不写数据库）。")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["export", "apply"])
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args()
    (export if a.cmd == "export" else apply)(a.dry_run)
