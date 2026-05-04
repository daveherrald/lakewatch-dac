# Detection-as-Code: drift detection on the workspace
# An analyst disabled a rule in the UI. drift-check catches it.
# Re-applying from Git restores the canonical state.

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
Type "# Compare every detection in the repo against the workspace"
Enter
Sleep 800ms
Type "make drift-check ENV=lakewatch-lab"
Sleep 300ms
Enter
Sleep 12000ms

Type "clear"
Enter
Sleep 700ms

Type "# Re-apply from Git restores the canonical schedule"
Enter
Sleep 800ms
Type "./lib/apply-env.sh lakewatch-lab"
Sleep 300ms
Enter
Sleep 18000ms

Type "clear"
Enter
Sleep 700ms

Type "make drift-check ENV=lakewatch-lab"
Sleep 300ms
Enter
Sleep 10000ms
