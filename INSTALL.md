# Installing KMP Mobile Skills

The skills are plain folders in the [Agent Skills](https://agentskills.io/specification) format, so you
can install them three ways:

1. **The `skills` CLI**: one command for any agent. Recommended if you use more than one tool.
2. **Your agent's own plugin or extension system**: Claude Code, Codex, Copilot CLI, VS Code and
   Gemini CLI can install the whole repo as a plugin.
3. **Copy or symlink** the folders into the directory your agent scans.

Install at **project level** (committed, so the whole team gets the skills) or **user level** (just
you, in every project). Project level is usually better for a team.

## Quick matrix

Checked December 2026 against each vendor's documentation. Rows or cells marked "unverified" are not
stated on an official page; see the tool's section below.

| Agent | Fastest install | Project folder it reads | User folder it reads |
|---|---|---|---|
| Claude Code | `/plugin marketplace add Kushpawan/kmp-mobile-skills` | `.claude/skills/` | `~/.claude/skills/` |
| OpenAI Codex | `codex plugin marketplace add Kushpawan/kmp-mobile-skills` | `.agents/skills/` | `~/.agents/skills/` |
| Cursor | `npx skills add Kushpawan/kmp-mobile-skills -a cursor` | `.agents/skills/`, `.cursor/skills/` (also `.claude/skills/`, `.codex/skills/`) | `~/.agents/skills/`, `~/.cursor/skills/` |
| Gemini CLI | `gemini extensions install https://github.com/Kushpawan/kmp-mobile-skills` | `.agents/skills/`, `.gemini/skills/` | `~/.agents/skills/`, `~/.gemini/skills/` |
| GitHub Copilot (CLI, cloud agent, IDEs) | `copilot plugin marketplace add Kushpawan/kmp-mobile-skills` | `.github/skills/`, `.agents/skills/`, `.claude/skills/` | `~/.copilot/skills/`, `~/.agents/skills/` |
| VS Code (Copilot chat) | **Chat: Manage Plugin Marketplaces** (below) | `.github/skills/`, `.agents/skills/`, `.claude/skills/` | `~/.copilot/skills/`, `~/.agents/skills/` |
| Windsurf | `npx skills add Kushpawan/kmp-mobile-skills -a windsurf` | `.agents/skills/`, `.windsurf/skills/` (legacy) | `~/.agents/skills/` |
| JetBrains Junie | `npx skills add Kushpawan/kmp-mobile-skills -a junie` | `.junie/skills/`, `.agents/skills/` | `~/.junie/skills/`, `~/.agents/skills/` |
| Android Studio, built-in agent (Gemini) | copy into `.agents/skills/` | `.agents/skills/`, `.android-studio/skills/` | `~/.agents/skills/`, `~/.android-studio/skills/` |
| Android Studio, other agents over ACP | install for that agent (its own row) | the agent's own folders (unverified) | the agent's own folders (unverified) |
| Xcode 27, agents launched by Xcode | copy into the agent's Xcode config folder | not documented by Apple | `~/Library/Developer/Xcode/CodingAssistant/ClaudeAgentConfig/skills/` for Claude Agent (unverified) |

Agents change quickly. If a path or command here stops working, your agent's documentation is the
source of truth. Please open an issue so we can fix this page.

## 1. The `skills` CLI (any agent)

Needs Node.js 22.20 or later. The CLI is [vercel-labs/skills](https://github.com/vercel-labs/skills); it
detects installed agents and asks which skills to install. Repos installed this way are listed on
[skills.sh](https://skills.sh).

```bash
# interactive: choose skills and target agents
npx skills add Kushpawan/kmp-mobile-skills

# see what the repo contains without installing
npx skills add Kushpawan/kmp-mobile-skills --list

# one skill, one agent, no prompts
npx skills add Kushpawan/kmp-mobile-skills --skill kmp-crash-triage -a cursor -y

# user level (all projects) instead of the current project
npx skills add Kushpawan/kmp-mobile-skills -g
```

Update or remove later with `npx skills update` and `npx skills remove`. Run `npx skills --help` for
every option. The CLI sends anonymous install telemetry; set `DISABLE_TELEMETRY=1` or `DO_NOT_TRACK=1`
to opt out.

The CLI has no Android Studio or Xcode target. For those, see their sections below.

## 2. Plugin and extension systems

### Claude Code

```text
/plugin marketplace add Kushpawan/kmp-mobile-skills
/plugin install kmp-mobile-skills@kmp-mobile-skills
```

This installs every skill **and** the `kotlin-reviewer` / `swift-reviewer` subagents. Skills are
namespaced: call one directly with `/kmp-mobile-skills:<skill-name>`, or just describe the task.

To give the whole team the plugin, commit this to the project's `.claude/settings.json`:

```json
{
  "extraKnownMarketplaces": {
    "kmp-mobile-skills": {
      "source": { "source": "github", "repo": "Kushpawan/kmp-mobile-skills" }
    }
  },
  "enabledPlugins": {
    "kmp-mobile-skills@kmp-mobile-skills": true
  }
}
```

Committing the file turns the plugin on but does not download it. Each teammate runs this once per
clone:

```bash
claude plugin install kmp-mobile-skills@kmp-mobile-skills --scope project
```

Update with `claude plugin update kmp-mobile-skills@kmp-mobile-skills`, or open `/plugin`, select the
marketplace and choose **Update marketplace**. Auto-update is off by default for third-party
marketplaces; you can turn it on in the **Marketplaces** tab of `/plugin`. Remove with
`/plugin uninstall kmp-mobile-skills@kmp-mobile-skills`. Source:
[Claude Code plugin docs](https://code.claude.com/docs/en/plugins/install).

### OpenAI Codex

```bash
codex plugin marketplace add Kushpawan/kmp-mobile-skills
```

Then open `/plugins` inside Codex and install **KMP Mobile Skills**. The repo ships
`.codex-plugin/plugin.json` and `.agents/plugins/marketplace.json` for this. Without the plugin, Codex
reads skills from `.agents/skills/` in the repository and `~/.agents/skills/`. Source:
[Codex plugin docs](https://developers.openai.com/codex/plugins/build).

### GitHub Copilot

Copilot reads the same skill folders in the Copilot CLI, the Copilot cloud agent and code review on
GitHub.com, and agent mode in VS Code, Visual Studio and JetBrains IDEs. Project skills go in
`.github/skills/`, `.agents/skills/` or `.claude/skills/`; personal skills go in `~/.copilot/skills/`
or `~/.agents/skills/`. IDE support depends on your IDE and plugin version. Source:
[About agent skills](https://docs.github.com/en/copilot/concepts/agents/about-agent-skills).

**Copilot CLI**, whole repo as a plugin:

```bash
copilot plugin marketplace add Kushpawan/kmp-mobile-skills
copilot plugin install kmp-mobile-skills@kmp-mobile-skills
```

**Copilot cloud agent**: it uses the project skills committed to the repository it works on. Copy the
skills you want into `.github/skills/` or `.agents/skills/` (section 3) and commit them.

**`gh skill`** installs single skills. It arrived in GitHub CLI 2.90.0 and is still a preview feature
that may change without notice:

```bash
# project level (the default scope)
gh skill install Kushpawan/kmp-mobile-skills kmp-crash-triage --agent github-copilot

# user level
gh skill install Kushpawan/kmp-mobile-skills kmp-crash-triage --agent github-copilot --scope user

# every skill in the repo
gh skill install Kushpawan/kmp-mobile-skills --all --agent github-copilot
```

`--agent` also accepts other agents, for example `claude-code`, `codex`, `cursor`, `gemini-cli` and
`junie`. Source: [`gh skill install` manual](https://cli.github.com/manual/gh_skill_install).

### VS Code

Run **Chat: Manage Plugin Marketplaces** from the Command Palette, select **Add Marketplace...** and
enter `Kushpawan/kmp-mobile-skills`. Then open **Customize**, find the plugin and select **Install**.
Source: [Using plugins in your IDE](https://docs.github.com/en/copilot/how-tos/copilot-in-your-ide/customize-copilot/extend-copilot-with-tools-and-context/using-plugins).

You can also add the marketplace in your settings. VS Code marks this setting as experimental:

```json
"chat.plugins.marketplaces": ["Kushpawan/kmp-mobile-skills"]
```

Or copy skills into `.github/skills/` or `.agents/skills/` (see section 3).

### Gemini CLI

```bash
gemini extensions install https://github.com/Kushpawan/kmp-mobile-skills
```

The extension manifest is `gemini-extension.json`; skills are picked up from `skills/`. Source:
[Gemini CLI skills](https://geminicli.com/docs/cli/skills).

### JetBrains Junie

```bash
npx skills add Kushpawan/kmp-mobile-skills -a junie
```

Junie reads skills from `.junie/skills/` in the project and `~/.junie/skills/` for your user. It also
reads `.agents/skills/` in a trusted project and `~/.agents/skills/`. Junie does not load
`.claude/skills/` directly; when the Junie CLI finds skill folders from other agents, it offers to
import them into `.junie/skills/`. Source:
[Junie agent skills](https://junie.jetbrains.com/docs/agent-skills.html).

### Android Studio

Android Studio has its own agent (Agent Mode, powered by Gemini) and can also run other agents.

**Built-in agent.** From Android Studio Quail 1, the agent reads skills from `.agents/skills/` or
`.android-studio/skills/` at your project root or in your home folder. Older versions used `.skills/`
and `.agent/skills/`; move skills out of those folders when you upgrade. Source:
[Extend the agent with skills](https://developer.android.com/studio/gemini/skills).

```bash
git clone https://github.com/Kushpawan/kmp-mobile-skills.git ~/src/kmp-mobile-skills

# project level: run from your project root, then commit .agents/skills
mkdir -p .agents/skills
cp -R ~/src/kmp-mobile-skills/skills/* .agents/skills/

# or user level, for every project
mkdir -p ~/.agents/skills
ln -s ~/src/kmp-mobile-skills/skills/* ~/.agents/skills/
```

The agent picks a skill when your request matches its description. To call one directly, type `@`
in the agent chat and choose the skill.

These skills complement Google's [android/skills](https://github.com/android/skills) pack, which you
install with `android skills add <skill-name>` from the
[Android CLI](https://developer.android.com/tools/agents/android-skills). Google's pack covers
Android-only work; this pack covers shared Kotlin Multiplatform code and the iOS side. See
[Using other skill packs](docs/using-with-other-skill-packs.md) for how the two fit together.

**Other agents (Bring Your Own Agent).** Android Studio can run agents that support the Agent Client
Protocol (ACP), such as Claude Agent, Codex and Antigravity. The feature started as a preview in the
Android Studio Rabbit 2 canary. You choose an agent in the agent window; more agents are under
**Settings > Tools > AI > Agents**. Source:
[Android Developers Blog, September 2026](https://android-developers.googleblog.com/2026/09/build-your-way-use-any-ai-agent-in-android-studio.html).

Google says these agents "automatically load project skills", but does not say from which folders.
We expect each agent to use its own folders, for example `.claude/skills/` for Claude Agent and
`.agents/skills/` for Codex. This is unverified. Install the skills for that agent with section 1, 2
or 3. If you use both the built-in agent and Codex, `.agents/skills/` serves both.

### Xcode

Xcode 27 can run third-party agents (Claude Agent, Codex and Gemini) inside Xcode. An agent you start
in Terminal can also use Xcode through MCP. Apple's pages do not say which project folders these
agents read skills from.

**Agents that Xcode launches.** Xcode keeps a separate configuration folder for each agent, and Apple
says you can "create your own skills" there:

- `~/Library/Developer/Xcode/CodingAssistant/ClaudeAgentConfig`
- `~/Library/Developer/Xcode/CodingAssistant/codex`
- `~/Library/Developer/Xcode/CodingAssistant/gemini`

These settings apply only when Xcode launches the agent, not when you run the same agent in Terminal.
Apple does not name a skills subfolder. For Claude Agent, `ClaudeAgentConfig/skills/` follows Claude's
usual layout and community reports say it works; we have not confirmed it. We have not confirmed a
skills folder for Codex or Gemini inside Xcode. Source:
[Extending and customizing agents](https://developer.apple.com/documentation/xcode/extending-and-customizing-agents).

```bash
# Claude Agent inside Xcode (unverified path)
mkdir -p ~/Library/Developer/Xcode/CodingAssistant/ClaudeAgentConfig/skills
ln -s ~/src/kmp-mobile-skills/skills/* ~/Library/Developer/Xcode/CodingAssistant/ClaudeAgentConfig/skills/
```

**Plug-ins.** Xcode also installs plug-ins that bundle skills, subagents and MCP servers: open
Intelligence settings, click the **Plug-ins** row under **Agents in Xcode**, click **Add Plug-in** and
choose **Add from URL**. We have not tested this with this repository, so we do not know if Xcode
accepts its plugin manifests.

**External agents.** To let an agent that you start in Terminal build and edit your Xcode project,
choose **Xcode > Settings > Intelligence** and set **Allow External Agents to Use Xcode Tools** to
**Always** or **While Xcode is Open**. Then connect the agent to Xcode's MCP server:

```bash
# Claude Code
claude mcp add --transport stdio xcode -- xcrun mcpbridge

# Codex
codex mcp add xcode -- xcrun mcpbridge
```

That agent keeps reading skills from its usual folders, so install this pack for it with section 1,
2 or 3. Source:
[Giving external agents access to Xcode](https://developer.apple.com/documentation/xcode/giving-external-agents-access-to-xcode).

**Apple's own skills.** Xcode ships skills for Swift and SwiftUI work. You can export them for other
agents to use. The command below comes from the command-line help in Xcode 27.2; Apple's pages above
do not document it.

```bash
# write Xcode's skills into a folder your agent reads; add --replace-existing to overwrite
xcrun agent skills export --output-dir ~/.claude/skills
```

Apple's skills cover Swift and SwiftUI; this pack covers the Kotlin Multiplatform side and the
Kotlin-Swift boundary, so the two work together. See
[Using other skill packs](docs/using-with-other-skill-packs.md).

### Cursor and Windsurf

Use the `skills` CLI (section 1) or copy the folders (section 3). Cursor reads `.agents/skills/` and
`.cursor/skills/`, and also loads `.claude/skills/` and `.codex/skills/`. Source:
[Cursor skills](https://cursor.com/docs/skills).

The repo ships `.cursor-plugin/plugin.json`. Cursor's current docs say that importing plugins from a
GitHub repository needs a `.cursor-plugin/marketplace.json` file, which this repo does not ship yet, so
use the CLI or a copy for now.

Windsurf's skills documentation now redirects to the Devin documentation, which reads `.agents/skills/`
and the legacy `.windsurf/skills/` in a project, and `~/.agents/skills/` for your user. Source:
[Cascade skills](https://docs.windsurf.com/windsurf/cascade/skills).

## 3. Copy or symlink (any agent, no tooling)

```bash
git clone https://github.com/Kushpawan/kmp-mobile-skills.git ~/src/kmp-mobile-skills

# user level, for agents that read ~/.agents/skills
# (Codex, Cursor, Gemini CLI, Copilot, Windsurf, Junie, the Android Studio agent)
mkdir -p ~/.agents/skills
ln -s ~/src/kmp-mobile-skills/skills/* ~/.agents/skills/

# Claude Code reads ~/.claude/skills instead
mkdir -p ~/.claude/skills
ln -s ~/src/kmp-mobile-skills/skills/* ~/.claude/skills/

# Claude Code subagents (optional)
mkdir -p ~/.claude/agents
ln -s ~/src/kmp-mobile-skills/agents/*.md ~/.claude/agents/
```

For project level, copy the folders you want into the project's `.agents/skills/` (and
`.claude/skills/` for Claude Code) and commit them. Update with `git pull` in the clone.

Want only some skills? Symlink or copy just those folders. Each skill is self-contained, but some
skills name others in their "Related skills" section; the agent simply skips a related skill that is
not installed.

## Check that it works

Open a Kotlin Multiplatform project and ask:

> "Which skills do you have for Kotlin Multiplatform crashes?"

The agent should mention `kmp-crash-triage`. In Claude Code, `/plugin` lists the installed plugin
and `/kmp-mobile-skills:` autocompletes every skill. In Android Studio, type `@` in the agent chat to
see the skills it found. In Xcode, type `/` in the coding assistant to list the skills it has.

## Requirements

- A Kotlin Multiplatform project built with Gradle (Kotlin 2.x recommended).
- iOS build, link and simulator steps need **macOS with Xcode**. On other systems those checks are
  reported as `NOT RUN`, never as passed.
- Scripts bundled in skills need **Python 3.10+** (standard library only).
- The `skills` CLI needs **Node.js 22.20+**.
