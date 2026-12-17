# Prompt 03: Zero shot vs Few Shot 

**Task:** Classification - Query , complaint or feedback

## Zero shot ( before )
```
Classify as complaint , query or a feedback
"My order has  arrived safely, thanks!"
```

## Few shot (after)
```
Classify as complaint , query or feedback.
"Where is my invoice?" -> query
"Great service , thanks !" -> feedback
"Item arrived broken" - > complaint

user-message-to-classify : "My order has not arrived
```

## Scores (1 to 5)
| Tool | Version | Relevance | Format | Tone | Accuracy |
|------|---------|-----------|--------|------|----------|
| ChatGPT | zero | 5 | 5 | 5 | 5 |
| ChatGPT | after | 5 | 5 | 5  | 5  |
| Gemini | zero |  5| 4 | 4 | 5  |
| Gemini | Few |  5 | 4 | 4 | 5 |



## Failure observed
some changes in explanation 
## Change made
made changes in prompt and got the want solution
## Result after change
Improved

## Honest conclusion
after changing the prompt also in some application,but it is not giving any solution which we want
