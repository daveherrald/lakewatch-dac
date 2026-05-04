# Detection-as-Code: an existing detection
# A rule is a YAML file. SQL goes in the body, ATT&CK in the metadata.

Output recordings/gifs/02-existing-detection.gif

Require zsh
Require bat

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
Type "bat detections/credential-access/password-spraying.yaml | head -32"
Sleep 300ms
Enter
Sleep 14000ms
