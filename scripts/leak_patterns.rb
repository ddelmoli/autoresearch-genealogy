# frozen_string_literal: true

# leak_patterns.rb: passwords, access keys, email addresses and local paths in tracked files.
#
# The name and record-id checks in privacy-audit-repo cannot see these. Two gates load
# this file, so that they cannot drift apart: privacy-audit-repo (the pre-commit hook)
# and validate-repo (CI, where there is no private denylist and the audit cannot run).
#
# A finding gives the KIND, the file and the line. It never repeats the text it matched,
# because a report that quotes a password has leaked it again.
#
# LIMITS. It reads the files as they are now, not history. It knows the common key formats
# and quoted assignments such as a password set to a string. A secret in another form
# passes, so an `ok` here is not proof that a file is clean.
#
# The idea of this check comes from github.com/starl3xx/ethical-genealogy-agent-kit
# (MIT License). This is a separate implementation.
module LeakPatterns
  RULES = {
    "GitHub token" => /\b(?:gh[pousr]_[A-Za-z0-9]{20,}|github_pat_[A-Za-z0-9_]{20,})/,
    "API key" => /\bsk-[A-Za-z0-9_-]{20,}/,
    "AWS access key" => /\b(?:AKIA|ASIA)[0-9A-Z]{16}\b/,
    "Google API key" => /\bAIza[0-9A-Za-z_-]{35}/,
    "Slack token" => /\bxox[abeoprs]-[A-Za-z0-9-]{10,}/,
    "private key" => /-----BEGIN (?:[A-Z]+ )*PRIVATE KEY-----/,
    "local path" => %r{(?:/Users|/home)/[A-Za-z0-9][A-Za-z0-9._-]*/|\b[A-Za-z]:\\Users\\[A-Za-z0-9]|\bfile:///[A-Za-z0-9]}
  }.freeze

  # A quoted value given to a name that says it is secret, in code, JSON or YAML.
  ASSIGNED = /(?:password|passwd|api[_-]?key|secret|access[_-]?token|auth[_-]?token)["']?\s*(?::|=>|=)\s*["']([^"'\s]{8,})["']/i
  # Stand-ins: your_key_here, <token>, ${VAR}, {value}, xxxxxxxx, example-password.
  STAND_IN = /\A[<$\{\[]|your[_-]|example|placeholder|changeme|\A(.)\1+\z/i

  EMAIL = /\b[A-Za-z0-9._%+-]+@((?:[A-Za-z0-9-]+\.)+[A-Za-z]{2,})\b/
  # Names reserved for examples (RFC 2606), and addresses that reach nobody.
  SAFE_DOMAIN = /(?:\A|\.)(?:example\.(?:com|org|net)|example|test|invalid|localhost|users\.noreply\.github\.com)\z/i
  # Addresses an archive publishes for enquiries. Add one only after seeing it on the
  # archive's own site. Never add a private person's address to silence a finding.
  PUBLISHED_EMAILS = %w[w.eckstein@ikg-wien.at noreply@anthropic.com].freeze

  # The kinds of leak on one line, or an empty list.
  def self.kinds(line)
    found = RULES.select { |_, pattern| line.match?(pattern) }.keys
    found << "assigned secret" if line.scan(ASSIGNED).flatten.any? { |value| !value.match?(STAND_IN) }
    email = line.to_enum(:scan, EMAIL).map { Regexp.last_match }.any? do |m|
      !m[1].match?(SAFE_DOMAIN) && !PUBLISHED_EMAILS.include?(m[0].downcase)
    end
    found << "email address" if email
    found
  end

  # [{ path:, line:, kind: }] for text that has already been read as UTF-8.
  def self.findings(path, text)
    text.each_line.with_index(1).flat_map do |line, number|
      kinds(line).map { |kind| { path: path, line: number, kind: kind } }
    end
  end
end
