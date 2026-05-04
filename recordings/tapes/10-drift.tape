# Detection-as-Code: drift detection on the workspace
# touch-check answers "did someone edit a rule outside CI?" (version bumped)
# drift-check answers "what differs from Git right now?" (field-level diff)
# Re-applying from Git reconciles both.

Output recordings/gifs/10-drift.gif

Require zsh
Require lakewatch
Require make

Set Shell "zsh"
Set FontSize 16
Set Width 2000
Set Height 1100
Set Theme "Catppuccin Mocha"
Set Padding 20
Set TypingSpeed 35ms

Hide
Show

Sleep 700ms
Type "# Did anyone edit a rule outside CI?"
Enter
Sleep 800ms
Type "make touch-check ENV=lakewatch-lab"
Sleep 300ms
Enter
Sleep 6000ms

Type "clear"
Enter
Sleep 700ms

Type "# What exactly differs from Git?"
Enter
Sleep 800ms
Type "make drift-check ENV=lakewatch-lab"
Sleep 300ms
Enter
Sleep 8000ms

Type "clear"
Enter
Sleep 700ms

Type "# Reconcile by re-applying from Git"
Enter
Sleep 800ms
Type "./lib/apply-env.sh lakewatch-lab"
Sleep 300ms
Enter
Sleep 18000ms

Type "clear"
Enter
Sleep 700ms

Type "make touch-check ENV=lakewatch-lab && make drift-check ENV=lakewatch-lab"
Sleep 300ms
Enter
Sleep 9000ms
