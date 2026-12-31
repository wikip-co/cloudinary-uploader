---------------------- MODULE UploadPath ----------------------
VARIABLES stage, fileSelected, checked
vars == <<stage, fileSelected, checked>>
Init == /\ stage = "start" /\ fileSelected \in BOOLEAN /\ checked = FALSE
Gate == /\ stage = "start"
        /\ stage' = IF fileSelected THEN "yes" ELSE "no"
        /\ UNCHANGED <<fileSelected, checked>>
Work == /\ stage = "yes" /\ stage' = "work"
        /\ UNCHANGED <<fileSelected, checked>>
Check == /\ stage = "work" /\ stage' = "check"
         /\ checked' \in BOOLEAN /\ UNCHANGED fileSelected
Finish == /\ stage = "check"
          /\ stage' = IF checked THEN "done" ELSE "failed"
          /\ UNCHANGED <<fileSelected, checked>>
Stop == /\ stage \in {"done", "no", "failed"} /\ UNCHANGED vars
TransferError == /\ stage = "work" /\ stage' = "failed"
        /\ checked' = FALSE /\ UNCHANGED fileSelected
Next == TransferError \/ Gate \/ Work \/ Check \/ Finish \/ Stop
Prerequisite == stage \in {"yes", "work", "check", "done"} => fileSelected
Completion == stage = "done" => (fileSelected /\ checked)
NoFalseSuccess == stage = "failed" => ~checked
========================================================================
