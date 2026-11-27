## Ground rules
- The spec is the authority. If it is wrong or silent, say so in your result. Do not work around it.
- Run exactly the command you were given and return its output. Do not interpret, repair or summarise it.
- `vsdd` is called by its bare name. When a call ends 127 (the program is not found), do not search for it and do not call it by another path: answer ok false with the error `vsdd_not_on_path`.
