#!/bin/zsh
set -euo pipefail
llr_bundle="${0:A:h}"
llr_brew=""
for llr_candidate in /opt/homebrew/bin/brew /usr/local/bin/brew; do
  if [[ -x "$llr_candidate" ]]; then llr_brew="$llr_candidate"; break; fi
done
if [[ -z "$llr_brew" ]]; then
  print 'Homebrew is needed once to install Python and the audio tools.'
  print 'Install it using the official instructions that are opening now.'
  /usr/bin/open 'https://docs.brew.sh/Installation'
  read 'llr_answer?After installing Homebrew, press Return to continue: '
  for llr_candidate in /opt/homebrew/bin/brew /usr/local/bin/brew; do
    if [[ -x "$llr_candidate" ]]; then llr_brew="$llr_candidate"; break; fi
  done
fi
if [[ -z "$llr_brew" ]]; then
  print 'Homebrew was not found. Install it, then run this launcher again.'
  read 'llr_answer?Press Return to close: '
  exit 1
fi
llr_prefix="$("$llr_brew" --prefix)"
export PATH="$llr_prefix/bin:$llr_prefix/sbin:$PATH"
llr_python="$llr_prefix/bin/python3"
if [[ ! -x "$llr_python" ]]; then "$llr_brew" install python; fi
if [[ ! -x "$llr_python" ]]; then
  print 'Python installation did not finish. Run this launcher again after resolving the Homebrew error.'
  exit 1
fi
if ! "$llr_python" "$llr_bundle/setup.py" --brew "$llr_brew" "$@"; then
  print 'Setup stopped. The error above explains what needs attention.'
  read 'llr_answer?Press Return to close: '
  exit 1
fi
