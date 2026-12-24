# Demo tour

About 12 minutes. Start both servers as described in the README, then open http://localhost:5173. The login page has a button for each demo officer; the password is `Demo@12345`.

If applications have been used up or everything is overdue, run `python -m app.cli reset-demo --yes` in `backend`. It deletes all data and recreates it with dates relative to today.

The interface starts in Marathi. Switch to English at any time with the button in the sidebar. The button changes the interface only. Names, addresses and remarks stay as they were entered, so the 25 sample applications include 16 in Marathi and 9 in English, at every stage of the workflow.

## 1. Clerk: verify and forward

1. Log in as **Tehsil Clerk**. "My work" counts this officer's applications; "Whole office" counts all of them. The priority list starts with overdue work.
2. Open **सुनीता रमेश पवार** and choose **Start verification**.
3. On **Documents**, view a file, then use **Record check** for each document. "Needs clarification", "Invalid" and "Not applicable" require an explanation.
4. Choose **Forward** and enter remarks. If a document is still unchecked, the dialog lists it and asks for confirmation, which is recorded.

## 2. Reviewer and final officer: decide

1. Log in as **Awwal Karkun**, open the same application, read the clerk's remarks, and forward it.
2. Log in as **Nayab Tahsildar** and **Approve** it. Approval marks the workflow only; no certificate is issued.
3. Open **History**: every step has the officer, role, time and remarks.

## 3. Return and resubmission

1. As the clerk, open **गणेश तुकाराम भोसले**, which was returned because income proof is missing.
2. On **Documents**, upload any small PDF or image as income proof.
3. Choose **Record resubmission**, correct the data if needed, and enter remarks. The application returns to the clerk stage and every document must be checked again. The old remarks remain.

## 4. Other things to try

- **प्रकाश विठ्ठल मोरे:** the declared income differs from the family total. The page points this out but decides nothing.
- **Permissions:** open an application that is with another officer. It is readable, with no action buttons, and the backend also refuses direct requests.
- **Search:** try a Marathi name, a reference number, or the filters. The address can be bookmarked.
- **Reports:** each figure shows how many applications it is based on.
- **Phone:** narrow the browser window. Actions stay at the bottom of the screen.

## 5. AI assistance

1. As the clerk, open **प्रकाश विठ्ठल मोरे** and choose the **AI assistance** tab, then **Get AI assistance**.
2. The review notes the income difference and lists the documents still to be checked. Labels show which points are automatic checks and which are AI suggestions. Mark a point as correct, not correct or ignored.
3. Choose **Forward** and **Insert AI draft**, edit the text, or cancel. The draft is not offered for approval or rejection.
4. **History** shows the review and your ratings, separate from workflow decisions.

If the AI model cannot be used, the page says why and shows the automatic checks only.
