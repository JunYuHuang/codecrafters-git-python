# Your Task

In this stage, you'll implement the `git ls-tree` command, which is used to inspect a tree object.

## Tree objects

In this stage, we'll deal with our next Git object type: [trees](https://git-scm.com/book/en/v2/Git-Internals-Git-Objects#_tree_objects).

Trees are used to store directory structures.

A tree object has multiple "entries". Each entry includes:

- A SHA-1 hash that points to a blob or tree object
    - If the entry is a file, this points to a blob object
    - If the entry is a directory, this points to a tree object
- The name of the file/directory
- The mode of the file/directory
    - This is a simplified version of the permissions you'd see in a Unix file system.
    - For files, the valid values are:
        - `100644` (regular file)
        - `100755` (executable file)
        - `120000` (symbolic link)
        - For directories, the value is `40000`
        - There are other values for submodules, but we won't be dealing with those in this challenge.

For example, if you had a directory structure like this:
```
your_repo/
    - file1
    - dir1/
        - file_in_dir_1
        - file_in_dir_2
    - dir2/
        - file_in_dir_3
```

The entries in the tree object would look like this:
```
40000 dir1 <tree_sha_1>
40000 dir2 <tree_sha_2>
100644 file1 <blob_sha_1>
```
- Line 1 (`40000 dir1 <tree_sha_1>`) indicates that `dir1` is a directory with the SHA hash `<tree_sha_1>`
- Line 2 (`40000 dir2 <tree_sha_2>`) indicates that `dir2` is a directory with the SHA hash `<tree_sha_2>`
- Line 3 (`100644 file1 <blob_sha_1>`) indicates that `file1` is a regular file with the SHA hash `<blob_sha_1>`

`dir1` and `dir2` would be tree objects themselves, and their entries would contain the files/directories inside them.

## The `ls-tree` command

The `git ls-tree` command is used to inspect a tree object.

For a directory structure like this:
```
your_repo/
    - file1
    - dir1/
        - file_in_dir_1
        - file_in_dir_2
    - dir2/
        - file_in_dir_3
```

The output of `git ls-tree` would look like this:
```
$ git ls-tree <tree_sha>
040000 tree <tree_sha_1>    dir1
040000 tree <tree_sha_2>    dir2
100644 blob <blob_sha_1>    file1
```

Note that the output is alphabetically sorted, this is how Git stores entries in the tree object internally.

In this stage you'll implement the `git ls-tree` command with the `--name-only` flag. Here's how the output looks with the `--name-only` flag:
```
$ git ls-tree --name-only <tree_sha>
dir1
dir2
file1
```

The tester uses `--name-only` since this output format is easier to test against.

We recommend implementing the full `ls-tree` output too since that'll require that you parse all data in the tree object, not just filenames.

## Tree Object Storage

Just like blobs, tree objects are stored in the `.git/objects` directory. If the hash of a tree object is `e88f7a929cd70b0274c4ea33b209c97fa845fdbc`, the path to the object would be `.git/objects/e8/8f7a929cd70b0274c4ea33b209c97fa845fdbc`.

The format of a tree object file looks like this (after Zlib decompression):
```
tree <size>\0
<mode> <name>\0<20_byte_sha>
<mode> <name>\0<20_byte_sha>
```

(The above code block is formatted with newlines for readability, but the actual file doesn't contain newlines)

- The file starts with `tree <size>\0`. This is the "object header", similar to what we saw with blob objects.
- After the header, there are multiple entries. Each entry is of the form `<mode> <name>\0<sha>`.
    - `<mode>` is the mode of the file/directory (check the previous section for valid values)
    - `<name>` is the name of the file/directory
    - `\0` is a null byte
    - `<20_byte_sha>` is the 20-byte SHA-1 hash of the blob/tree (this is **not** in hexadecimal format)

You can read more about the internal format of a tree object [here](https://stackoverflow.com/questions/14790681/what-is-the-internal-format-of-a-git-tree-object).

## Tests

The tester will use your program to initialize a new repository:
```
$ mkdir test_dir && cd test_dir
$ /path/to/your_program.sh init
```

It'll then write a tree object to the `.git/objects` directory.

It'll then run your program like this:
```
$ /path/to/your_program.sh ls-tree --name-only <tree_sha>
```

It'll verify that the output of your program matches the contents of the tree object.

For a directory structure like this:
```
your_repo/
    - file1
    - dir1/
        - file_in_dir_1
        - file_in_dir_2
    - dir2/
        - file_in_dir_3
```

The output expected is:
```
dir1
dir2
file1
```

## Notes

- In a tree object file, the SHA-1 hashes are not in hexadecimal format. They're just raw bytes (20 bytes long).
- In a tree object file, entries are sorted by their name. The output of `ls-tree` matches this order.

## How to pass this stage

### 1. Write code to pass this stage

Head over to your editor / IDE and implement your solution.

If you want a quick look at what functions to use or how to structure your code, we recommend looking at [Code Examples](https://app.codecrafters.io/courses/git/stages/kp1/code-examples).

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
            - format `ls-tree [--name-only] <tree_sha>` where `<tree_sha>`:
                - is a Git tree object in the local Git repo root dir
                - is a file at `<git-repo-root>/.git/objects/<tree_sha[:2]>/<tree_sha[2:]>`
    - output:
        - N/A
    - side effects:
        - if file `tree_fd` linked to `<tree_sha>` exists and flag `--name-only` is present,
            - prints a list of tree and blob object entries in `tree_fd` in ASC order by file name
                - list has 3 columns: `<mode> <object_type> <object_sha>`
        - if file `tree_fd` linked to `<tree_sha>` exists and flag `--name-only` is NOT present,
            - prints a list of tree and blob object entries in `tree_fd` in ASC order by file name
                - list only has 1 column: `<file_name>`
    - TODO: figure out how to test and imitate the real `git ls-tree` command
    - tree object anatomy (after zlib decompression):
        - content format (binary-encoded):
        ```
        tree <size>\0
        <mode> <name>\0<20_byte_sha>
        <mode> <name>\0<20_byte_sha>
        ```
        - no newline chars in actual contents
        - `<size>`: size in bytes of `<file>` before zlib compression
        - `\0`: a null byte
        - line 2: a Git blob or tree object entry
            - `<mode>`: mode of file or dir of values in the set:
                - 100644 (regular file)
                - 100755 (executable file)
                - 120000 (symbolic link)
                - 40000 (directories)
            - `<name>`: name of file or directory
            - `<20_byte_sha>`: SHA-1 hash as 20 raw bytes long (non-hexadecimal)
        - entries are sorted in ASC order by name
        - for string `tree_content` that represents the UTF8-encoded text content of the file linked to `file_content`:
            - let `first_null_pos` = index of 1st null byte `\0` in `tree_content`
            - object header:
                - `tree <size>\0` = `file_content[:first_null_pos]`
            - for each Git object entry:
                - int `null_pos` = index of current null byte char pos in `tree_content`
                - int `space_pos` = index of current space char in `tree_content` between the previous null byte char and the current null byte char
                - `<mode>` =
                    - if entry is a file object:
                        - `tree_content[space_pos - 6:space_pos]`
                    - if entry is a directory object:
                        - `tree_content[space_pos - 5:space_pos]`
                - `<name>` = `tree_content[space_pos + 1:null_pos]`
                - `<20_byte_sha>` = `tree_content[null_pos + 1:null_pos + 21]`
    - questions
        - does file size of 20 bytes == string of 20 chars?
            - yes
        - how to check if an entry in a tree object represents:
            - a regular file?
            - an executable file?
            - a symbolic link?
            - a directory?
- PEDAC: Examples
    - `ls-tree 3b18e512dba79e4c8300dd08aeb37f8e728b8dad`
        -
        ```
        $ git ls-tree <tree_sha>
        040000 tree <tree_sha_1>    dir1
        040000 tree <tree_sha_2>    dir2
        100644 blob <blob_sha_1>    file1
        ```
    - `ls-tree --name-only 3b18e512dba79e4c8300dd08aeb37f8e728b8dad`
        -
        ```
        $ git ls-tree --name-only <tree_sha>
        dir1
        dir2
        file1
        ```
- PEDAC: Data Structures And Algorithms
    - if file at `./.git/objects/<tree_sha[:2]>/<tree_sha[2:]>` doesn't exist,
        - throw error
    - set bool `is_name_only` to true if `--name-only` is present, else to false
    - open file `./.git/objects/<tree_sha[:2]>/<tree_sha[2:]` as `tree_file`
    - decompress file `tree_file` via `zlib` compression as `tree_decompressed_bytes` bytes
    - set string `tree_decompressed_str` to `tree_decompressed_bytes` converted to a string
    - set int `space_pos` to index of 2nd space char in `tree_decompressed_str`
    - set int `null_pos` to index of 2nd null byte char in `tree_decompressed_str`
    - while both `space_pos` and `null_pos` are not -1,
        - set string `mode` =
            - if entry is a file object:
                - `tree_content[space_pos - 6:space_pos]`
            - if entry is a directory object:
                - `tree_content[space_pos - 5:space_pos]`
        - set string `name` = `tree_content[space_pos + 1:null_pos]`
        - set string `sha_20_bytes` = `tree_content[null_pos + 1:null_pos + 21]`
        - if `is_name_only`,
            - print `name`
        - set `space_pos` = index of next space char in `tree_decompressed_str`
        - set `null_pos` = index of next null byte char in `tree_decompressed_str`
    - helper functions:
        - `is_tree_type(object_decompressed_str: string) -> bool`:
            - set `first_space_pos` = index of first ` ` space char in `object_decompressed_str`
            - return `object_decompressed_str[:first_space_pos]` == "tree"
        - `is_blob_type(object_decompressed_str: string) -> bool`:
            - set `first_space_pos` = index of first ` ` space char in `object_decompressed_str`
            - return `object_decompressed_str[:first_space_pos]` == "blob"
