# Your Task

In this stage, you'll implement support for creating a blob using the [git hash-object](https://git-scm.com/docs/git-hash-object) command.

## The `git hash-object` command

`git hash-object` is used to compute the SHA-1 hash of a Git object. When used with the `-w` flag, it also writes the object to the `.git/objects` directory.

Here's an example of using `git hash-object`:
```
# Create a file with some content
$ echo -n "hello world" > test.txt

# Compute the SHA-1 hash of the file + write it to .git/objects
$ git hash-object -w test.txt
95d09f2b10159347eece71399a7e2e907ea3df4f

# Verify that the file was written to .git/objects
$ file .git/objects/95/d09f2b10159347eece71399a7e2e907ea3df4f
.git/objects/95/d09f2b10159347eece71399a7e2e907ea3df4f: zlib compressed data
```

## Blob Object Storage (Recap)

As mentioned in the previous stage, each Git Blob is stored as a separate file in the `.git/objects` directory. The file contains a header and the contents of the blob object, compressed using Zlib.

The format of a blob object file looks like this (after Zlib decompression):
```
blob <size>\0<content>
```
- `<size>` is the size of the content (in bytes)
- `\0` is a null byte
- `<content>` is the actual content of the file

For example, if the contents of a file are `hello world`, the blob object file would look like this (after Zlib decompression):
```
blob 11\0hello world
```

## Tests

The tester will first initialize a new git repository using your program:
```
$ mkdir test_dir && cd test_dir
$ /path/to/your_program.sh init
```

It'll write some random data to a file:
```
$ echo "hello world" > test.txt
```

It'll then run your program like this:
```
$ ./your_program.sh hash-object -w test.txt
3b18e512dba79e4c8300dd08aeb37f8e728b8dad
```

The tester will verify that:
- Your program prints a 40-character SHA-1 hash to stdout
- The file written to `.git/objects` matches what the official `git` implementation would write

## Notes

- Although the object file is stored with zlib compression, the SHA-1 hash needs to be computed over the "uncompressed" contents of the file, not the compressed version.
- The input for the SHA-1 hash is the header (`blob <size>\0`) + the actual contents of the file, not just the contents of the file.

## How to pass this stage

### 1. Write code to pass this stage

Head over to your editor / IDE and implement your solution.

If you want a quick look at what functions to use or how to structure your code, we recommend looking at [Code Examples](https://app.codecrafters.io/courses/git/stages/jt4/code-examples).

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
            - format `hash-object -w <file>` where `<file>`:
                - is a name of a file that is at the local Git repo root dir
                - should be at `./<file>`
    - output:
        - N/A
    - side effects:
        - if `<file>` exists,
            - prints `<file>`'s SHA-1 40-char hash `file_sha`
            - creates a zlib-compressed blob file at `./git/<file_sha[:2]>/<file_sha[2:]>`
- PEDAC: Examples
    - `hash-object -w 3b18e512dba79e4c8300dd08aeb37f8e728b8dad`
- PEDAC: Data Structures And Algorithms
    - blob object anatomy (decompressed): `blob <size>\0<content>`
        - `<size>`: size in bytes of `<file>` before zlib compression
        - `\0`: a null byte
        - `<contents>`: contents of `<file>`
    - if `command` doesn't match expected syntax format,
        - return
    - if `file` doesn't exist,
        - return
    - open `file` as file descriptor object `file_fd`
    - set `size` = size of `file` in bytes
    - set `content` = all read text content in `file_fd` in UTF-8 encoding
    - open binary file descriptor object `blob_fd`
    - write the following as bytes in order to `blob_fd`:
        - string `blob `
        - `size`
        - `\0` (null byte)
        - `content`
    - compress `blob_fd` via zlib as `blob_compressed`
    - set `file_sha` to `file` converted to a SHA-1 40-char string
    - create new directory at `./.git/objects/<file_sha[:2]>`
    - set `blob_name` to `<file_sha[2:]>`
    - write `blob_compressed` to file at `./.git/<file_sha[:2]>/<blob_name>`
    - close `file_fd`
    - close `blob_fd`
    - close `blob_compressed`
