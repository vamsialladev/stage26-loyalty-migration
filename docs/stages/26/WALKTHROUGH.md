# Offline walkthrough

Meridian Global Group is fictional and the data is synthetic. Nothing is deployed. You need Python 3.11 or newer, and no Docker for the first part: the pages show a saved run of the two real services.

You will see one wrong version stopped, approve a good one, and find out why nobody may approve their own release. Allow about eight minutes.

## Start

From the repository folder. `reset` deletes only the synthetic database, and what this stage started in Docker.

```powershell
python -m meridian reset
```

```powershell
python -m meridian demo
```

```powershell
python -m meridian serve
```

Open http://localhost:8026/modernization. When a step names a person, pick them under **Viewing as** and press **Switch**. After each button, press **Show the updated page**.

## 1. The question (1 minute)

Read **Decision**. The new service gives the same answers. The page still asks for the first wave only, because nobody has shown a yearly saving.

## 2. A version that looks right and is wrong (2 minutes)

1. Open **Releases**, then **REL-260002**. Its status is **Stopped by the gate**.
2. Read the first line: both services agree with themselves. Each one's totals fit its own records.
3. Read the list of differences below it. Half a point was rounded up and not to the even number. 14 of the 120 records have two answers.
4. There is no approve button here. The server refuses it for everybody.

## 3. A person approves, and not the one who asked (2 minutes)

1. Open **REL-260008**. It is **Awaiting approval**. The Head of Platform recommended it.
2. As **Head of Platform**, there is no approve button.
3. Switch to the **CTO**. Write a reason and press **Approve**.
4. Switch to the **Loyalty business owner**. Write a reason and press **Appeal**. The release needs a new recommendation. The approval stays in the history.

## 4. What if hiring stops? (1 minute)

Open **Waves and cost**. If hiring stops, members move later, and fewer may move this year. The tests keep their quarter in every plan. In the worst one they need two weeks of outside help. The capacity plans come from Stage 25.

## 5. What was tried (2 minutes)

Open **Proof**. Open a few checks. Then read the last list: what this does not show.

## With Docker: run the services yourself

It needs 15 GB of free disk space, and the internet the first time.

```powershell
python -m meridian contract
```

It builds both services, compares them, plants the faults, breaks a migration, and moves a group of members and back. A run that fails a check saves nothing and says which one.

## End

```powershell
python -m meridian reset
```
