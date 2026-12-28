#!/usr/bin/env ruby
# frozen_string_literal: true
#
# test_leak_patterns.rb: each kind of leak is found, stand-ins pass, and nothing is quoted.
#   ruby scripts/test_leak_patterns.rb      (exit 0 = pass)
#
# Every leak below is joined at run time. Written whole, it would be a finding here.

require_relative "leak_patterns"

AT = "@"
LEAKS = {
  "GitHub token" => ["gh" + "p_" + "a1B2" * 9, "github" + "_pat_" + "a1B2" * 9],
  "API key" => ["key sk" + "-ant-" + "a1B2" * 9],
  "AWS access key" => ["AK" + "IA" + "A1B2" * 4],
  "Google API key" => ["AI" + "za" + "a1B2c" * 7],
  "Slack token" => ["xo" + "xb-" + "1234567890-abc"],
  "private key" => ["-----BEGIN " + "PRIVATE KEY-----", "-----BEGIN RSA " + "PRIVATE KEY-----"],
  "local path" => ["see /Us" + "ers/someone/notes", "/ho" + "me/someone/x", "C:\\Us" + "ers\\someone",
                   "file:" + "///tmp/x"],
  "assigned secret" => ["pass" + 'word = "hunter2hunter2"', '"api' + '_key": "a1B2c3D4e5"',
                        "sec" + "ret => 'a1B2c3D4e5'"],
  "email address" => ["write to someone" + AT + "gmail.com", "someone" + AT + "mail.example.co.uk",
                      "ok" + AT + "example.com and someone" + AT + "gmail.com"]
}.freeze

CLEAN = [
  "t@example.com", "riley@example.test", "t@example.invalid", "w.eckstein@ikg-wien.at",
  "the screen is not all /Users/...", "/Users/<name>/notes", "~/Files/Genealogy", "/tmp/roster.md",
  'password = "your_password_here"', 'api_key: "<your key>"', 'token = "${GH_TOKEN}"',
  'api_key = "xxxxxxxxxxxx"', 'password = os.environ["PW"]', "the password manager fills it",
  "risk-assessment-of-a-very-long-name", "@reviewer", "@./CLAUDE.method.md"
].freeze

failures = []
LEAKS.each do |kind, lines|
  lines.each_with_index do |line, i|
    failures << "missed #{kind} (case #{i + 1})" unless LeakPatterns.kinds(line).include?(kind)
  end
end
CLEAN.each { |line| failures << "false alarm on #{line}: #{LeakPatterns.kinds(line)}" unless LeakPatterns.kinds(line).empty? }

secret = LEAKS["GitHub token"].first
found = LeakPatterns.findings("a.md", "clean\n#{secret}\n")
failures << "wrong place: #{found.map { |f| [f[:path], f[:line]] }}" unless found.map { |f| [f[:path], f[:line]] } == [["a.md", 2]]
failures << "a finding repeats the secret" if found.to_s.include?(secret)

if failures.empty?
  puts "test_leak_patterns.rb: ok (#{LEAKS.values.flatten.length} leaks, #{CLEAN.length} clean lines)"
else
  failures.each { |f| warn "FAIL #{f}" }
  exit 1
end
