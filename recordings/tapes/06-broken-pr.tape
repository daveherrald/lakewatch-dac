# Detection-as-Code: the linter catches common authoring mistakes
# A draft detection with three deliberate problems gets flagged by validate.

Output recordings/gifs/06-broken-pr.gif

Require zsh
Require bat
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
Type "# A draft impossible-travel detection lands in detections/"
Enter
Sleep 800ms
Type "cp demo/broken-detection-example.yaml detections/credential-access/impossible-travel.yaml"
Enter
Sleep 1500ms

Type "bat detections/credential-access/impossible-travel.yaml"
Sleep 300ms
Enter
Sleep 13000ms

Type "clear"
Enter
Sleep 700ms

Type "make validate"
Sleep 300ms
Enter
Sleep 9000ms

Hide
Type "rm detections/credential-access/impossible-travel.yaml"
Enter
Show
