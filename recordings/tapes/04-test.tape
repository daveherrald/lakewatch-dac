# Detection-as-Code: replay synthetic events through the real Spark engine
# Tests run on Databricks SQL so there's no dialect divergence with prod.

Output recordings/gifs/04-test.gif

Require zsh
Require bat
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
Type "bat tests/fixtures/password-spraying.json | head -22"
Sleep 300ms
Enter
Sleep 10000ms

Type "clear"
Enter
Sleep 700ms

Type "make test"
Sleep 300ms
Enter
Sleep 18000ms
