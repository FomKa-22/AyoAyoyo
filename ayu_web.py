from os import environ as os_env
# ===== НАЛАДЫ =====
API_ID = os_env.get("API_ID", "")          # з my.telegram.org
API_HASH = os_env.get("API_HASH", "")        # з my.telegram.org
GHOST = True         # не чытаць, не "друкуе", не анлайн
KEEP_DELETED = True  # пакідаць чужыя выдаленыя паведамленні
DIR = "ayogram_web"
# ==================
import os, re, subprocess, sys

def run(*c, **k): subprocess.run(c, check=True, **k)

def patch(path, old, new):
    p = os.path.join(DIR, path)
    s = open(p, encoding="utf-8").read()
    if new in s: return
    if old not in s: sys.exit(f"Не знайшоў месца для патча: {path}")
    open(p, "w", encoding="utf-8").write(s.replace(old, new, 1))

if not (API_ID and API_HASH): sys.exit("Упішы API_ID і API_HASH уверсе файла")
if not os.path.exists(DIR):
    run("git", "clone", "--depth", "1", "https://github.com/Ajaxy/telegram-tt", DIR)

C = "src/api/gramjs/methods/client.ts"
if GHOST:
    patch(C, "  const shouldReturnTrue = Boolean(params.shouldReturnTrue);\n",
"""  const shouldReturnTrue = Boolean(params.shouldReturnTrue);

  // AYU ghost
  if (request instanceof GramJs.messages.ReadHistory || request instanceof GramJs.channels.ReadHistory
    || request instanceof GramJs.messages.ReadDiscussion || request instanceof GramJs.messages.SetTyping
    || request instanceof GramJs.messages.ReadMessageContents
    || request instanceof GramJs.channels.ReadMessageContents) return undefined;
  if (request instanceof GramJs.account.UpdateStatus) request.offline = true;
""")
    patch(C, "  client.invokeBeacon(request, dcId);",
"""  if (request instanceof GramJs.account.UpdateStatus) request.offline = true; // AYU
  client.invokeBeacon(request, dcId);""")

if KEEP_DELETED:
    M = "src/global/actions/apiUpdaters/messages.ts"
    patch(M, "  // Channel update\n",
"""  // AYU: чужыя паведамленні не выдаляем, а пазначаем
  ids = ids.filter((id) => {
    const peerId = chatId || selectCommonBoxChatId(global, id);
    const msg = peerId ? selectChatMessage(global, peerId, id) : undefined;
    if (!msg || msg.isOutgoing) return true;
    const text = msg.content.text;
    if (text && !text.text.startsWith('[выдалена] ')) {
      global = updateChatMessage(global, peerId!, id, {
        content: { ...msg.content, text: { text: `[выдалена] ${text.text}` } },
      });
    }
    return false;
  });

  // Channel update
""")
    s = open(os.path.join(DIR, M), encoding="utf-8").read()
    for name in ("selectCommonBoxChatId", "updateChatMessage"):
        if not re.search(r"import \{[^}]*\b%s\b" % name, s): print("УВАГА: праверце імпарт", name)

env = dict(os.environ, TELEGRAM_API_ID=API_ID, TELEGRAM_API_HASH=API_HASH)
run("npm", "install", cwd=DIR, env=env)
run("npm", "run", "build:production", cwd=DIR, env=env)
print("Гатова: статыка ў", os.path.join(DIR, "dist"))
