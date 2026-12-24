# Compared with Git

Lode reads what Git writes: loose objects, packs, packed references, SHA-1 and SHA-256 repositories, alternates, shallow clones, linked worktrees and index versions 2 to 4. It reads only. It never starts Git, checks out a file, runs a hook or follows a filter.

Every object is hashed again and compared with its name before it is used. Git does that when objects arrive, not each time it reads them.

## Where the answers differ

- **Repeated lines.** `blame` compares versions with another algorithm than Git. Where the same line stands several times in a file, the two may pair it differently. On six real projects with 11,528 lines, 98 of 100 got the same commit.
- **Merges.** `follow`, `blame` and the pages follow first parents. What a branch brought in belongs to the merge.
- **Renames.** `follow` goes through renames but not through copies, and it stops where a file was added.
- **Clocks.** If the dates of commits run far backwards, `git rev-list A..B` can list commits although B is an ancestor of A. Lode orders by parents and shows nothing.
- **Names.** Lode refuses a name that is both a branch and a tag when they point to different commits. Git picks the tag and warns.
- **Words.** With `-w`, letters outside A to Z count as part of a word.

## What is refused

Reftables, split and sparse indexes, and expressions with dates or the reflog such as `main@{yesterday}` give an error that says so. A version that holds a file name that is not UTF-8 cannot be read. Objects over 64 MB and chains of more than 64 differences are errors too.

A very large commit is compared for exact moves only, so an edited rename in it looks like a file that was removed and one that was added.

## Repositories from strangers

A repository can be made to harm its reader. Lode bounds the depth of folders, the length of tag chains, the number of comparisons and the size of what it unpacks, and it shows names and messages as text. A test breaks repositories at random places, and Lode has to answer each command with a result or an error, never with a crash.

## Check it yourself

`mise run oracle` puts the same questions to Git and Lode, about the examples and about random histories in six forms of storage, 2,207 in all. It needs Git and Python. Add your own repositories:

```sh
python3 tests/oracle/git.py ~/projects/yours
```
