# Detection-as-Code: rollback is just another commit
# The version increments on every accepted change, including a revert.

Output recordings/gifs/11-rollback.gif

Require zsh
Require lakewatch
Require jq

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
Type "# Identify a deployed rule and read its current version"
Enter
Sleep 800ms
Type "RULE_ID=$(command lakewatch --profile lakewatch-lab list rule | grep 'Password Spraying' | awk '{print $2}')"
Enter
Sleep 4000ms
Type "lakewatch --profile lakewatch-lab get rule $RULE_ID --output json | jq '{displayName: .metadata.displayName, version: .metadata.version}'"
Sleep 300ms
Enter
Sleep 8000ms

Type "clear"
Enter
Sleep 700ms

Type "# Re-apply from Git, version increments"
Enter
Sleep 800ms
Type "./lib/apply-env.sh lakewatch-lab"
Sleep 300ms
Enter
Sleep 18000ms

Type "clear"
Enter
Sleep 700ms

Type "lakewatch --profile lakewatch-lab get rule $RULE_ID --output json | jq '{displayName: .metadata.displayName, version: .metadata.version}'"
Sleep 300ms
Enter
Sleep 8000ms
