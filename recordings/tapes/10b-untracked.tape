# Detection-as-Code: untracked rules in the workspace
# Did anyone create a rule from scratch in the UI? untracked-check finds
# workspace rules with no corresponding source YAML.

Output recordings/gifs/10b-untracked.gif

Require zsh
Require lakewatch
Require make

Set Shell "zsh"
Set FontSize 22
Set Width 2000
Set Height 1100
Set Theme "Catppuccin Mocha"
Set Padding 20
Set TypingSpeed 35ms

Hide
Show

Sleep 700ms
Type "# Anything in the workspace that has no YAML in detections/?"
Enter
Sleep 800ms
Type "make untracked-check ENV=lakewatch-lab"
Sleep 300ms
Enter
Sleep 9000ms

Type "clear"
Enter
Sleep 700ms

Type "# This rule wasn't authorized; delete it from the workspace"
Enter
Sleep 800ms
Type "RULE_ID=$(command lakewatch --profile lakewatch-lab list rule | grep 'AdHoc' | awk '{print $2}')"
Enter
Sleep 4000ms
Type "lakewatch --profile lakewatch-lab delete rule $RULE_ID"
Sleep 300ms
Enter
Sleep 45000ms

Type "clear"
Enter
Sleep 700ms

Type "make untracked-check ENV=lakewatch-lab"
Sleep 300ms
Enter
Sleep 8000ms
