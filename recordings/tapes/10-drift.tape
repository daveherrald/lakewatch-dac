# Detection-as-Code: drift detection on apply
# Someone manually edited a rule in the workspace. The apply restores Git as truth.

Output recordings/gifs/10-drift.gif

Require zsh
Require lakewatch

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
Type "# A workspace rule was manually edited out-of-band"
Enter
Sleep 800ms
Type "lakewatch --profile lakewatch-lab list rule | grep 'manually edited'"
Sleep 300ms
Enter
Sleep 8000ms

Type "clear"
Enter
Sleep 700ms

Type "# Re-applying from Git restores the canonical version"
Enter
Sleep 800ms
Type "./lib/apply-env.sh lakewatch-lab"
Sleep 300ms
Enter
Sleep 18000ms

Type "clear"
Enter
Sleep 700ms

Type "lakewatch --profile lakewatch-lab list rule | grep -E 'Credential Stuffing|manually edited'"
Sleep 300ms
Enter
Sleep 8000ms
