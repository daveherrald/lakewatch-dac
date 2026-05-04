# Detection-as-Code: repo overview
# A repo that holds detection rules, not a UI. Same shape as application code.

Output recordings/gifs/01-overview.gif

Require zsh
Require tree
Require bat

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
Type "tree -L 2 -I __pycache__ detections lib tests .github"
Sleep 300ms
Enter
Sleep 7000ms

Type "clear"
Enter
Sleep 700ms

Type "bat README.md | head -40"
Sleep 300ms
Enter
Sleep 9000ms
