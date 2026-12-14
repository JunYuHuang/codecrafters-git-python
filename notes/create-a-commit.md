# Your Task

In this stage, you'll implement the `git commit-tree` command, which creates a commit object.

## Commits

The last git object we'll be dealing with in this challenge is the [commit object](https://git-scm.com/book/en/v2/Git-Internals-Git-Objects#_git_commit_objects).

A commit object file looks like this (before Zlib compression):
```
commit <size>\0tree <tree_sha>
parent <parent_sha>
author <name> <<email>> <timestamp> <timezone>
committer <name> <<email>> <timestamp> <timezone>

<commit message>
```
- The file starts with `commit <size>\0` (same header pattern as blob and tree objects).
- After the header, the content is plain text (not binary).
- Each line ends with a newline character (`\n`).
- The tree and parent SHAs are in hexadecimal format (40 characters), unlike with tree objects, where they're `20` bytes.
- There's a blank line between the metadata and the commit message.
- The timestamp format is: `<seconds_since_epoch> <timezone_offset>` (e.g., `1234567890 +0000`).

Here's an example of a commit object:
```
commit 177\0tree 4b825dc642cb6eb9a060e54bf8d69288fbee4904
parent 3b18e512dba79e4c8300dd08aeb37f8e728b8dad
author John Doe <john@example.com> 1234567890 +0000
committer John Doe <john@example.com> 1234567890 +0000

Initial commit
```

You can read more about the commit object format [here](https://stackoverflow.com/questions/22968856/what-is-the-file-format-of-a-git-commit-object-data-structure).


## The `git commit-tree` Command

The `git commit-tree` command creates a commit object.

For example:
```
$ mkdir test_dir && cd test_dir
$ git init
Initialized empty Git repository in /path/to/test_dir/.git/

# Create a tree, get its SHA
$ echo "hello world" > test.txt
$ git add test.txt
$ git write-tree
4b825dc642cb6eb9a060e54bf8d69288fbee4904

# Create the initial commit
$ git commit-tree 4b825dc642cb6eb9a060e54bf8d69288fbee4904 -m "Initial commit"
3b18e512dba79e4c8300dd08aeb37f8e728b8dad

# Write some changes, get another tree SHA
$ echo "hello world 2" > test.txt
$ git add test.txt
$ git write-tree
5b825dc642cb6eb9a060e54bf8d69288fbee4904

# Create a new commit with the new tree SHA and parent
$ git commit-tree 5b825dc642cb6eb9a060e54bf8d69288fbee4904 -p 3b18e512dba79e4c8300dd08aeb37f8e728b8dad -m "Second commit"
6c18e512dba79e4c8300dd08aeb37f8e728b8dad
```

The output of `git commit-tree` is the 40-character SHA-1 hash of the commit object that was written to `.git/objects`.

## Tests

Your program will be invoked like this:
```
$ ./your_program.sh commit-tree <tree_sha> -p <commit_sha> -m <message>
```

Your program must create a commit object and print its 40-character SHA-1 hash to stdout.

To keep things simple:

- You'll receive exactly one parent commit.
- You'll receive exactly one line in the message.
- You're free to hardcode any valid name and email for the author/committer fields.
- You can use any valid timestamp (e.g., current time or a hardcoded value).

The tester will verify your changes by reading the commit object from the `.git` directory using the `git show` command.


## Notes

- The author and committer lines are usually the same for simple commits. You can hardcode values like `John Doe <john@example.com> 1234567890 +0000`.

## How to pass this stage

### 1. Write code to pass this stage

Head over to your editor / IDE and implement your solution.

If you want a quick look at what functions to use or how to structure your code, we recommend looking at [Code Examples](https://app.codecrafters.io/courses/git/stages/jm9/code-examples).

### 2. Submit code

To run tests, make changes to your code and run the submit command:
```
codecrafters submit # Visit https://codecrafters.io/cli to install
```

To run tests, make changes to your code and run the following commands:
```
git add .
git commit --allow-empty -m "[any message]"
git push origin master
```

# Notes:

- PEDAC: Problem
    - input:
        - `command`: string
            - in format `commit-tree <tree_sha> [-p <commit_sha>] -m <message>`
                - `<tree_sha>` = 40-char SHA-1 hexadecimal hash string of a Git tree object to commit
                - `<commit_sha>` = 40-char SHA-1 hexadecimal hash string of a Git commit object
                - `<message>` = double-quotes enclosed string that represents the Git commit message e.g., `"Initial commit"`
    - output:
        - N/A
    - side effects:
        - creates a Git commit object stored in a Git project root dir at:
            - `.git/objects/<new_commit_sha[0:2]>/<new_commit_sha[2:40]>`
                - where `<new_commit_sha?` is the 40-char SHA-1 hexadecimal string of the new Git commit object's contents
        - prints `<new_commit_sha>`
        - if called with `[-p <commit_sha>]` flag,
            - adds line `"parent <commit_sha>` right after commit header in commit object body content
    - commit object anatomy (after zlib decompression):
        - content format (if command called w/o optional `-p <commit_sha>` flag):
        ```
        commit <size>\0tree <tree_sha>
        author <name> <<email>> <timestamp> <timezone>
        committer <name> <<email>> <timestamp> <timezone>

        <commit message>
        ```
        - content format (if command called w/ optional `-p <commit_sha>` flag):
        ```
        commit <size>\0tree <tree_sha>
        parent <parent_sha>
        author <name> <<email>> <timestamp> <timezone>
        committer <name> <<email>> <timestamp> <timezone>

        <commit message>
        ```
        - all lines are binary-encoded given the plaintext content
        - each line ends with a newline `\n` char
        - line 6 is a blank line (i.e., just a newline char)
        - `<size>` = length (in bytes) of rest of plain text contents
        - `<tree_sha>` = content of commit object minus header as a 40-char hexadecimal SHA-1 hash string or optionally passed in `<commit_sha>` ?
        - `<parent_sha>` = 40-char hexadecimal SHA-1 hash string of a tree object to be committed
        - `<timestamp>` = seconds since epoch e.g., `1234567890`
        - `<timezone>` = timezone offset e.g., `+0000`
        - `<commit message>` = variable length commit message string
        - `author` and `committer` values can be hardcoded dummy values
    - questions:
        - how to get seconds since epoch in Python?
        - how to get timezone offset in Python?
        - in the commit object,
            - where does `<tree_sha>` in line 1 (commit header) come from?
                - from `<tree_sha>` argument when running command in form `commit-tree <tree_sha> [-p <commit_sha>] -m <message>`
            - where does `<parent_sha>` in line 2 come from?
                - from `<commit_sha>` argument when running command in form `commit-tree <tree_sha> -p <commit_sha> -m <message>`
                - this line only exists if command called and passes the optional flag `-p <commit_sha>`
        - can commit message `<message>` be empty?
            - let's assume it can't be
- PEDAC: Examples
    - ex.1
        ```
        $ mkdir test_dir && cd test_dir
        $ git init
        Initialized empty Git repository in /path/to/test_dir/.git/

        # Create a tree, get its SHA
        $ echo "hello world" > test.txt
        $ git add test.txt
        $ git write-tree
        4b825dc642cb6eb9a060e54bf8d69288fbee4904

        # Create the initial commit
        $ git commit-tree 4b825dc642cb6eb9a060e54bf8d69288fbee4904 -m "Initial commit"
        3b18e512dba79e4c8300dd08aeb37f8e728b8dad

        # Write some changes, get another tree SHA
        $ echo "hello world 2" > test.txt
        $ git add test.txt
        $ git write-tree
        5b825dc642cb6eb9a060e54bf8d69288fbee4904

        # Create a new commit with the new tree SHA and parent
        $ git commit-tree 5b825dc642cb6eb9a060e54bf8d69288fbee4904 -p 3b18e512dba79e4c8300dd08aeb37f8e728b8dad -m "Second commit"
        6c18e512dba79e4c8300dd08aeb37f8e728b8dad
        ```
- PEDAC: Data Structures And Algorithms
    - if command not called in form `commit-tree <tree_sha> [-p <commit_sha>] -m <message>`,
        - exit and print error
    - if command called in form `commit-tree <tree_sha> -m <message>`,
        - exit and print error if `<tree_sha>`'s tree object file doesn't exist
        - exit and print error if `<tree_sha>` is not a tree object
        - exit and print error if `<message>` is not enclosed with double quotes
    - set bool `has_commit_sha` to false
    - if command called in form `commit-tree <tree_sha> -p <commit_sha> -m <message>`,
        - exit and print error if `<commit_sha>`'s tree object file doesn't exist
        - exit and print error if `<commit_sha>` is not a commit object
        - exit and print error if `<message>` is not enclosed with double quotes
        - set `has_commit_sha` to true
    - set int `timestamp` to seconds since epoch time
    - set string `timezone` to timezone offset
    - set bytes `commit_contents_uncompressed_bytes` from string:
        ```
        "author John Doe <john@example.com> <timestamp> <timezone>\n" +
        "committer John Doe <john@example.com> <timestamp> <timezone>\n" +
        "\n" +
        "<message[1:-1]\n>
        ```
    - set bytes `new_commit_sha` to bytes from empty string
    - if `has_commit_sha`,
        - prepend bytes `"parent <commit_sha>"` to `commit_contents_uncompressed_bytes`
    - prepend bytes `"tree <tree_sha>\n"` to `commit_contents_uncompressed_bytes`
    - set int `commit_size` to length of `commit_contents_uncompressed_bytes`
    - prepend bytes `commit <commit_size>\0>` to `commit_contents_uncompressed_bytes`
    - set string `new_commit_sha` from `commit_contents_uncompressed_bytes` as 40-char SHA-1 hexadecimal hash string
    - create dir at `.git/objects/<new_commit_sha[0:2]>` if needed
    - open file `commit_fd` at `.git/objects/<new_commit_sha[0:2]>/<new_commit_sha[2:]>` with write permissions in bytes mode
    - write zlib-compressed `commit_contents_uncompressed_bytes` to `commit_fd`
    - close file `commit_fd`
    - return `new_commit_sha`
    - helper functions:
        - `does_object_exist(sha1_hash: string, object_type: string = "") -> boolean`:
            - returns true if:
                - there exists a file in `./git/objects` associated with the 40-char SHA-1 hexadecimal hash string `sha1_hash`
                - the file associated with `sha1_hash` matches the Git object type `object_type` if `object_type` is not an empty string
            - else returns false
