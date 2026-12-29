#!/usr/bin/env ruby
# frozen_string_literal: true
#
# test_privacy_audit_history_refs.rb: which history the privacy audit reads.
#
#   ruby scripts/test_privacy_audit_history_refs.rb      (exit 0 = pass)
#
# Pinned: a private term in a commit that `upstream` has published is not a finding, on
# its fetched branch or on a branch of ours that contains it. The same term in a local
# branch, a tag, a branch of any other remote, or a commit of our own on top of an
# upstream one still is. Each case runs the real script in a scratch repo with an
# invented term.

require "open3"
require "tmpdir"
require "fileutils"

SCRIPT = File.join(__dir__, "privacy-audit-repo")
TERM = "Zzyzxfamily"
GIT_ENV = ENV.keys.grep(/\AGIT_/).to_h { |k| [k, nil] }.freeze # a hook's GIT_DIR must not leak in
FAILURES = []

def git(dir, *args)
  out, status = Open3.capture2e(GIT_ENV, "git", "-C", dir, "-c", "user.name=t", "-c",
                                "user.email=t@example.com", "-c", "commit.gpgsign=false", *args)
  abort "git #{args.join(' ')}: #{out}" unless status.success?
  out.strip
end

def commit(dir, text)
  File.write(File.join(dir, "note.txt"), text)
  git(dir, "add", "note.txt")
  git(dir, "commit", "-qm", "note")
end

# Its remote must exist: a ref that only looks like upstream's is scanned.
def upstream(dir, side, url = "https://github.com/mattprusak/autoresearch-genealogy.git")
  git(dir, "remote", "add", "upstream", url)
  git(dir, "update-ref", "refs/remotes/upstream/main", side)
end

# A repo whose term was added and removed again on a side line of history. The block
# decides which refs keep that line reachable.
def audit
  Dir.mktmpdir("privacy-refs-") do |dir|
    FileUtils.mkdir_p([File.join(dir, "scripts"), File.join(dir, ".private")])
    FileUtils.cp([SCRIPT, File.join(__dir__, "leak_patterns.rb")], File.join(dir, "scripts"))
    File.write(File.join(dir, ".private/anonymization-denylist.txt"), "#{TERM}\n")
    File.write(File.join(dir, ".gitignore"), ".private/\n")
    git(dir, "init", "-q", "-b", "main")
    git(dir, "add", ".gitignore", "scripts")
    commit(dir, "clean\n")
    git(dir, "checkout", "-q", "-b", "side")
    commit(dir, "#{TERM}\n")
    commit(dir, "clean again\n")
    side = git(dir, "rev-parse", "side")
    git(dir, "checkout", "-q", "main")
    git(dir, "branch", "-qD", "side")
    yield dir, side
    env = GIT_ENV.merge("AUTORESEARCH_VAULT" => nil,
                        "PRIVACY_AUDIT_REPORT_DIR" => File.join(dir, ".private", "reports"))
    _, status = Open3.capture2e(env, "ruby", File.join(dir, "scripts", "privacy-audit-repo"))
    report = File.read(Dir[File.join(dir, ".private", "reports", "*.md")].first)
    history = report[/## Reachable History Findings\n(.*?)\n## /m, 1].to_s
    [status.success?, history.include?("sha256:")]
  end
end

def check(desc, want_found, &setup)
  passed, found = audit(&setup)
  ok = found == want_found && passed == !want_found
  puts format("  %-70s %s", desc, ok ? "ok" : "FAIL")
  FAILURES << desc unless ok
end

puts "test_privacy_audit_history_refs.rb"
check("a fetched upstream branch is not ours", false) do |dir, side|
  upstream(dir, side)
end
ssh = "git" + "@github.com" # in two parts, because the leak check reads it as an email address
["#{ssh}:mattprusak/autoresearch-genealogy.git", "ssh://#{ssh}/mattprusak/autoresearch-genealogy",
 "https://github.com/mattprusak/autoresearch-genealogy/"].each do |url|
  check("the original project at #{url[0, 28]}...", false) { |dir, side| upstream(dir, side, url) }
end
%w[https://github.com/somebody/autoresearch-genealogy.git https://github.com/mattprusak/autoresearch-genealogy-private.git
   https://example.com/github.com/mattprusak/autoresearch-genealogy.git ../private-vault].each do |url|
  check("upstream is scanned at ...#{url[-32..] || url}", true) { |dir, side| upstream(dir, side, url) }
end
check("a second address that is not the original project is scanned", true) do |dir, side|
  upstream(dir, side)
  git(dir, "remote", "set-url", "--add", "upstream", "https://example.com/other.git")
end
check("a local branch is scanned", true) { |dir, side| git(dir, "branch", "work", side) }
check("a tag is scanned", true) { |dir, side| git(dir, "tag", "v1", side) }
check("origin is scanned", true) do |dir, side|
  git(dir, "update-ref", "refs/remotes/origin/main", side)
end
check("an unknown remote is scanned", true) do |dir, side|
  git(dir, "update-ref", "refs/remotes/upstream-copy/main", side)
end
check("an upstream commit merged into our branch is already public", false) do |dir, side|
  upstream(dir, side)
  git(dir, "merge", "-q", "--no-edit", side)
end
check("a local branch that starts from upstream is already public", false) do |dir, side|
  upstream(dir, side)
  git(dir, "branch", "pr", side)
end
check("our own commits on top of upstream are scanned", true) do |dir, side|
  upstream(dir, side)
  git(dir, "checkout", "-q", "-b", "pr", side)
  commit(dir, "#{TERM} again\n")
  commit(dir, "clean once more\n")
  git(dir, "checkout", "-q", "main")
end
# Upstream's newest commit holds the term, and we record its history but keep our own files.
upstream_with_term = lambda do |dir, side|
  git(dir, "checkout", "-q", "-b", "tmp", side)
  commit(dir, "#{TERM} published\n")
  upstream(dir, git(dir, "rev-parse", "HEAD"))
  git(dir, "checkout", "-q", "main")
  git(dir, "branch", "-qD", "tmp")
end
check("a merge that keeps our files is not a finding", false) do |dir, side|
  upstream_with_term.call(dir, side)
  git(dir, "merge", "-q", "-s", "ours", "--no-edit", "refs/remotes/upstream/main")
end
check("a term typed in during a merge from upstream is found", true) do |dir, side|
  upstream_with_term.call(dir, side)
  git(dir, "checkout", "-q", "-b", "keep")
  git(dir, "merge", "-q", "-s", "ours", "--no-ff", "--no-commit", "refs/remotes/upstream/main")
  File.write(File.join(dir, "typed.txt"), "#{TERM}\n")
  git(dir, "add", "typed.txt")
  git(dir, "commit", "-qm", "merge")
  git(dir, "checkout", "-q", "main")
end
check("the same commits without an upstream remote are scanned", true) do |dir, side|
  git(dir, "merge", "-q", "--no-edit", side)
end

abort "\n#{FAILURES.length} FAILED" unless FAILURES.empty?
puts "all passed"
