#!/usr/bin/env bash
# Apple Mail CLI: list / search / read / move / trash, no third-party deps.
# Reads Mail's local Envelope Index via sqlite3, changes mail via JXA.
set -eo pipefail

MAIL_ROOT="${MAIL_ROOT:-$(ls -d "$HOME"/Library/Mail/V*/ 2>/dev/null | sort -V | tail -1)}"
DB="${MAIL_ROOT}MailData/Envelope Index"
[ -f "$DB" ] || { echo "找不到 Mail 数据：~/Library/Mail/V*/MailData/Envelope Index" >&2; exit 1; }
DBRO="file:${DB}?mode=ro"

SEP=$'\x1f'

die() { echo "$*" >&2; exit 1; }
esc() { printf '%s' "$1" | sed "s/'/''/g"; }
json_esc() { printf '%s' "$1" | sed 's/\\/\\\\/g; s/"/\\"/g'; }

jxa() { osascript -l JavaScript "$@"; }

account_uuid() {
  jxa -e '
function run(a){
  var M = Application("Mail");
  var hit = M.accounts().filter(function(x){return x.name() === a[0]})[0];
  return hit ? hit.id() : "";
}' "$1"
}

decode_urls() {
  # stdin: one url per line -> stdout: "account<TAB>decoded path"
  local urls=()
  while IFS= read -r u; do urls+=("$u"); done
  jxa -e '
function run(urls){
  var M = Application("Mail");
  var names = {};
  M.accounts().forEach(function(a){ names[a.id()] = a.name(); });
  return urls.map(function(u){
    var m = u.match(/^[a-z]+:\/\/([^\/]+)\//);
    var acct = (m && names[m[1]]) ? names[m[1]] : "?";
    var path = decodeURIComponent(u.replace(/^[a-z]+:\/\/[^\/]+\//, ""));
    return acct + "\t" + path;
  }).join("\n");
}' "${urls[@]}"
}

mailbox_rowid() { # $1 mailbox last-path-component, $2 optional account name
  local name="$1" account="${2:-}" where="1=1"
  if [ -n "$account" ]; then
    local uuid; uuid=$(account_uuid "$account"); [ -n "$uuid" ] || return 1
    where="url like '%${uuid}%'"
  fi
  local ids=() urls=()
  while IFS="$SEP" read -r id url; do [ -n "$id" ] && { ids+=("$id"); urls+=("$url"); }; done < \
    <(sqlite3 -separator "$SEP" "$DBRO" "select ROWID, url from mailboxes where $where;")
  local paths; paths=$(printf '%s\n' "${urls[@]}" | decode_urls)
  local i=0 path
  while IFS=$'\t' read -r _acct path; do
    local base="${path##*/}"
    if [ "$base" = "$name" ] || [ "$path" = "$name" ]; then echo "${ids[$i]}"; return 0; fi
    i=$((i+1))
  done <<< "$paths"
  return 1
}

cmd_accounts() {
  jxa -e '
function run(){
  return Application("Mail").accounts().map(function(a){return a.name() + "\t" + a.id()}).join("\n");
}'
}

cmd_mailboxes() {
  local account="" where="total_count > 0"
  while [ $# -gt 0 ]; do
    case "$1" in
      --account) account="$2"; shift 2;;
      *) die "未知参数: $1";;
    esac
  done
  if [ -n "$account" ]; then
    local uuid; uuid=$(account_uuid "$account"); [ -n "$uuid" ] || die "找不到账户: $account"
    where="$where and url like '%${uuid}%'"
  fi
  local rows; rows=$(sqlite3 -separator "$SEP" "$DBRO" \
    "select ROWID, url, total_count, unread_count from mailboxes where $where order by url;")
  local urls=() totals=() unreads=()
  while IFS="$SEP" read -r _id url total unread; do
    [ -n "$url" ] && { urls+=("$url"); totals+=("$total"); unreads+=("$unread"); }
  done <<< "$rows"
  local paths; paths=$(printf '%s\n' "${urls[@]}" | decode_urls)
  local i=0
  printf "%-30s %-45s %7s %7s\n" "ACCOUNT" "MAILBOX" "TOTAL" "UNREAD"
  while IFS=$'\t' read -r acct path; do
    printf "%-30s %-45s %7s %7s\n" "$acct" "$path" "${totals[$i]}" "${unreads[$i]}"
    i=$((i+1))
  done <<< "$paths"
}

cmd_query() { # list | search
  local unread=0 account="" mailbox="" limit=20 from="" subject="" query="" since="" until=""
  while [ $# -gt 0 ]; do
    case "$1" in
      --unread) unread=1; shift;;
      --account) account="$2"; shift 2;;
      --mailbox) mailbox="$2"; shift 2;;
      --limit) limit="$2"; shift 2;;
      --from) from="$2"; shift 2;;
      --subject) subject="$2"; shift 2;;
      --query) query="$2"; shift 2;;
      --since) since="$2"; shift 2;;
      --until) until="$2"; shift 2;;
      *) die "未知参数: $1";;
    esac
  done
  case "$limit" in ''|*[!0-9]*) die "--limit 必须是数字";; esac

  local conds=()
  [ "$unread" = 1 ] && conds+=("m.read = 0")
  if [ -n "$account" ]; then
    local uuid; uuid=$(account_uuid "$account"); [ -n "$uuid" ] || die "找不到账户: $account"
    conds+=("mb.url like '%${uuid}%'")
  fi
  if [ -n "$mailbox" ]; then
    local mid; mid=$(mailbox_rowid "$mailbox" "$account") || die "找不到邮箱: $mailbox"
    conds+=("m.mailbox = ${mid}")
  fi
  [ -n "$from" ] && conds+=("a.address like '%$(esc "$from")%'")
  [ -n "$subject" ] && conds+=("s.subject like '%$(esc "$subject")%'")
  if [ -n "$query" ]; then
    local q; q=$(esc "$query")
    conds+=("(a.address like '%${q}%' or s.subject like '%${q}%')")
  fi
  [ -n "$since" ] && conds+=("m.date_received >= $(date -j -f '%Y-%m-%d' "$since" +%s)")
  [ -n "$until" ] && conds+=("m.date_received < $(date -j -f '%Y-%m-%d' "$until" +%s)")

  local where="m.deleted = 0" c
  for c in "${conds[@]}"; do where="$where and $c"; done

  local rows; rows=$(sqlite3 -separator "$SEP" "$DBRO" \
    "select m.ROWID, m.date_received, m.read, m.flagged,
            coalesce(a.address,''), coalesce(s.subject,''), coalesce(mb.url,'')
       from messages m
       left join subjects s on s.ROWID = m.subject
       left join addresses a on a.ROWID = m.sender
       left join mailboxes mb on mb.ROWID = m.mailbox
      where $where
      order by m.date_received desc
      limit $limit;")

  local urls=() lines=()
  while IFS= read -r line; do
    [ -n "$line" ] || continue
    lines+=("$line")
    urls+=("$(printf '%s' "$line" | awk -F "$SEP" '{print $7}')")
  done <<< "$rows"

  local paths=""; [ ${#urls[@]} -gt 0 ] && paths=$(printf '%s\n' "${urls[@]}" | decode_urls)
  local pidx=0 path acct
  printf "%6s  %-16s  %-2s  %-32s  %s\n" "ID" "DATE" "F" "FROM" "SUBJECT"
  for line in "${lines[@]}"; do
    local id epoch read flag addr subj url
    IFS="$SEP" read -r id epoch read flag addr subj url <<< "$line"
    local date_str f="-"
    case "$epoch" in
      ''|*[!0-9]*) date_str="-";;
      *) date_str=$(date -r "$epoch" '+%Y-%m-%d %H:%M');;
    esac
    [ "$read" = 0 ] && f="U"
    [ "$flag" = 1 ] && { [ "$f" = "-" ] && f="F" || f="${f}F"; }
    local mbname=""
    if [ -n "$paths" ]; then
      mbname=$(printf '%s\n' "$paths" | sed -n "$((pidx+1))p" | cut -f2)
    fi
    pidx=$((pidx+1))
    printf "%6s  %-16s  %-2s  %-32s  %s  [%s]\n" "$id" "$date_str" "$f" "$addr" "$subj" "$mbname"
  done
}

cmd_read() {
  local id="${1:-}"; case "$id" in ''|*[!0-9]*) die "用法: mail.sh read <id>";; esac
  jxa -e '
function run(a){
  var id = parseInt(a[0], 10);
  var M = Application("Mail");
  function* walk(mbs){ for (var i=0;i<mbs.length;i++){ var mb=mbs[i]; yield mb; try { yield* walk(mb.mailboxes()); } catch(e){} } }
  var accts = M.accounts();
  for (var ai=0; ai<accts.length; ai++) {
    var acct = accts[ai], mbs;
    try { mbs = acct.mailboxes(); } catch(e){ continue; }
    for (var mb of walk(mbs)) {
      var found; try { found = mb.messages.whose({id:id})(); } catch(e){ continue; }
      if (found.length) {
        var m = found[0];
        var to = m.toRecipients().map(function(r){return r.address()}).join(", ");
        return "ID: " + id + "\nAccount: " + acct.name() + "\nMailbox: " + mb.name() +
          "\nFrom: " + m.sender() + "\nTo: " + to + "\nDate: " + m.dateReceived() +
          "\nSubject: " + m.subject() + "\n\n" + m.content();
      }
    }
  }
  return "NOT_FOUND";
}' "$id"
}

cmd_change() { # move | trash
  local mode="$1"; shift
  local ids=() mailbox="" account="" dry=0 yes=0
  while [ $# -gt 0 ]; do
    case "$1" in
      --mailbox) mailbox="$2"; shift 2;;
      --account) account="$2"; shift 2;;
      --dry-run) dry=1; shift;;
      --yes) yes=1; shift;;
      -*) die "未知参数: $1";;
      *) ids+=("$1"); shift;;
    esac
  done
  [ ${#ids[@]} -gt 0 ] || die "用法: mail.sh $mode <id...> [--mailbox 名称] [--account 账户] [--dry-run] [--yes]"
  [ "$mode" = move ] && [ -z "$mailbox" ] && die "move 需要 --mailbox"
  [ "$dry" = 1 ] || [ "$yes" = 1 ] || die "实际修改邮件需要 --yes；先用 --dry-run 预览并让用户确认"
  local idlist; idlist=$(IFS=,; printf "%s" "${ids[*]}")
  local dryjson=false; [ "$dry" = 1 ] && dryjson=true
  local payload
  payload=$(printf '{"mode":"%s","mailbox":"%s","account":"%s","dryRun":%s,"ids":[%s]}' \
    "$mode" "$(json_esc "$mailbox")" "$(json_esc "$account")" "$dryjson" "$idlist")
  jxa -e '
function run(a){
  var p = JSON.parse(a[0]);
  var M = Application("Mail");
  function* walk(mbs){ for (var i=0;i<mbs.length;i++){ var mb=mbs[i]; yield mb; try { yield* walk(mb.mailboxes()); } catch(e){} } }
  function findAccount(name){ var as=M.accounts(); for (var i=0;i<as.length;i++){ if (as[i].name()===name) return as[i]; } return null; }
  var ALIASES = {
    "INBOX":["INBOX","收件箱"], "收件箱":["收件箱","INBOX"],
    "Archive":["Archive","存档"], "存档":["存档","Archive"],
    "Sent Messages":["Sent Messages","已发送邮件"], "已发送邮件":["已发送邮件","Sent Messages"],
    "Deleted Messages":["Deleted Messages","已删除邮件"], "已删除邮件":["已删除邮件","Deleted Messages"],
    "Junk":["Junk","垃圾邮件"], "垃圾邮件":["垃圾邮件","Junk"],
    "Drafts":["Drafts","草稿"], "草稿":["草稿","Drafts"]
  };
  function findMailbox(acct, name){
    var mbs; try { mbs=acct.mailboxes(); } catch(e){ return null; }
    var names = ALIASES[name] || [name];
    for (var mb of walk(mbs)){
      for (var i=0;i<names.length;i++){
        if (mb.name().toLowerCase() === names[i].toLowerCase()) return mb;
      }
    }
    return null;
  }
  var TRASH = ["Trash","Deleted Messages","Deleted Items","已删除邮件","废纸篓","垃圾箱"];
  var want = {};
  p.ids.forEach(function(x){ var n=parseInt(x,10); if (n) want[n] = true; });
  var out = [];
  var accts = M.accounts();
  if (p.account) {
    var only = findAccount(p.account);
    if (!only) return "0\terror\t账户不存在: " + p.account;
    accts = [only];
  }
  for (var ai=0; ai<accts.length; ai++){
    var acct = accts[ai], mbs;
    try { mbs = acct.mailboxes(); } catch(e){ continue; }
    var target = null;
    if (p.mode === "trash") {
      for (var t=0; t<TRASH.length && !target; t++) target = findMailbox(acct, TRASH[t]);
    } else {
      target = findMailbox(acct, p.mailbox);
    }
    if (!target) continue;
    for (var mb of walk(mbs)){
      var arr;
      try { arr = mb.messages.id(); } catch(e){ continue; }
      var hits = [];
      for (var i=0; i<arr.length; i++){
        if (want[arr[i]]) { hits.push(i); delete want[arr[i]]; }
      }
      if (!hits.length) continue;
      if (mb.name() === target.name()) {
        for (var h=0; h<hits.length; h++) out.push(arr[hits[h]] + "\tskipped\t已在 " + target.name());
        continue;
      }
      hits.sort(function(x,y){ return y - x; });
      for (var h=0; h<hits.length; h++){
        var idx = hits[h], id = arr[idx];
        if (p.dryRun) { out.push(id + "\tdry-run\t" + target.name()); continue; }
        try { M.move(mb.messages[idx], {to: target}); out.push(id + "\tok\t" + target.name()); }
        catch(e){ out.push(id + "\terror\t" + e); }
      }
    }
  }
  for (var id in want) out.push(id + "\tnot-found\t");
  return out.join("\n");
}' "$payload"
}

cmd_flag() {
  local ids=() off=0 dry=0 yes=0
  while [ $# -gt 0 ]; do
    case "$1" in
      --off) off=1; shift;;
      --dry-run) dry=1; shift;;
      --yes) yes=1; shift;;
      -*) die "未知参数: $1";;
      *) ids+=("$1"); shift;;
    esac
  done
  [ ${#ids[@]} -gt 0 ] || die "用法: mail.sh flag <id...> [--off] [--dry-run|--yes]"
  [ "$dry" = 1 ] || [ "$yes" = 1 ] || die "实际修改邮件需要 --yes；先用 --dry-run 预览"
  local idlist; idlist=$(IFS=,; printf "%s" "${ids[*]}")
  local value=true; [ "$off" = 1 ] && value=false
  local dryjson=false; [ "$dry" = 1 ] && dryjson=true
  jxa -e '
function run(a){
  var ids = a[0].split(",").map(Number);
  var value = a[1] === "true";
  var dry = a[2] === "true";
  var M = Application("Mail");
  function* walk(mbs){ for (var i=0;i<mbs.length;i++){ var mb=mbs[i]; yield mb; try { yield* walk(mb.mailboxes()); } catch(e){} } }
  var want = {};
  ids.forEach(function(n){ if (n) want[n] = true; });
  var out = [];
  var accts = M.accounts();
  for (var ai=0; ai<accts.length; ai++){
    var mbs; try { mbs = accts[ai].mailboxes(); } catch(e){ continue; }
    for (var mb of walk(mbs)){
      var arr;
      try { arr = mb.messages.id(); } catch(e){ continue; }
      for (var i=0; i<arr.length; i++){
        if (!want[arr[i]]) continue;
        delete want[arr[i]];
        if (dry) { out.push(arr[i] + "\tdry-run\t" + value); continue; }
        try { mb.messages[i].flaggedStatus = value; out.push(arr[i] + "\tok\t" + value); }
        catch(e){ out.push(arr[i] + "\terror\t" + e); }
      }
    }
  }
  for (var id in want) out.push(id + "\tnot-found");
  return out.join("\n");
}' "$idlist" "$value" "$dryjson"
}

cmd_mkdir() {
  local name="" account="" dry=0 yes=0
  while [ $# -gt 0 ]; do
    case "$1" in
      --account) account="$2"; shift 2;;
      --dry-run) dry=1; shift;;
      --yes) yes=1; shift;;
      -*) die "未知参数: $1";;
      *) name="$1"; shift;;
    esac
  done
  [ -n "$name" ] && [ -n "$account" ] || die "用法: mail.sh mkdir <名称> --account 账户 [--dry-run|--yes]"
  [ "$dry" = 1 ] || [ "$yes" = 1 ] || die "实际创建文件夹需要 --yes；先用 --dry-run 预览"
  local dryjson=false; [ "$dry" = 1 ] && dryjson=true
  local payload
  payload=$(printf '{"name":"%s","account":"%s","dryRun":%s}' "$(json_esc "$name")" "$(json_esc "$account")" "$dryjson")
  jxa -e '
function run(a){
  var p = JSON.parse(a[0]);
  var M = Application("Mail");
  var acct = M.accounts().filter(function(x){return x.name()===p.account})[0];
  if (!acct) return "error\t账户不存在";
  function* walk(mbs){ for (var i=0;i<mbs.length;i++){ var mb=mbs[i]; yield mb; try { yield* walk(mb.mailboxes()); } catch(e){} } }
  var mbs; try { mbs = acct.mailboxes(); } catch(e){ return "error\t" + e; }
  for (var mb of walk(mbs)) { if (mb.name() === p.name) return "exists\t" + p.name; }
  if (p.dryRun) return "dry-run\t" + p.name;
  try { M.make({new:"mailbox", at: acct, withProperties:{name:p.name}}); return "ok\t" + p.name; }
  catch(e){ return "error\t" + e; }
}' "$payload"
}

usage() {
  cat <<'EOF'
用法: mail.sh <命令> [参数]

  accounts                                  列出账户
  mailboxes [--account 账户]                列出邮箱与数量
  list [--account A] [--mailbox M] [--unread] [--limit N]
  search [--query 关键词] [--from 发件人] [--subject 主题]
         [--since YYYY-MM-DD] [--until YYYY-MM-DD]
         [--account A] [--mailbox M] [--unread] [--limit N]
  read <id>                                 读全文
  move <id...> --mailbox 名称 [--account A] [--dry-run|--yes]
  trash <id...> [--dry-run|--yes]           移到废纸篓（真实执行需 --yes）
  flag <id...> [--off] [--dry-run|--yes]    加/去旗标
  mkdir <名称> --account A [--dry-run|--yes] 新建邮箱文件夹
EOF
}

cmd="${1:-usage}"; [ $# -gt 0 ] && shift
case "$cmd" in
  accounts) cmd_accounts ;;
  mailboxes) cmd_mailboxes "$@" ;;
  list) cmd_query "$@" ;;
  search) cmd_query "$@" ;;
  read) cmd_read "$@" ;;
  move) cmd_change move "$@" ;;
  trash) cmd_change trash "$@" ;;
  flag) cmd_flag "$@" ;;
  mkdir) cmd_mkdir "$@" ;;
  usage|-h|--help) usage ;;
  *) die "未知命令: $cmd" ;;
esac
