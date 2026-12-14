# Your Task

In this stage, you'll add support for reading a blob using the git `cat-file` command.

## Git objects

In this challenge, we'll deal with three [Git objects](https://git-scm.com/book/en/v2/Git-Internals-Git-Objects):

- Blobs (This stage)
    - These are used to store file data.
    - Blobs only store the contents of a file, not its name or permissions.
- Trees (Future stages)
    - These are used to store directory structures.
    - The information stored can include things like what files/directories are in a tree, their names and permissions.
- Commits (Future stages)
    - These are used to store commit data.
    - The information stored can include things like the commit message, author, committer, parent commit(s) and more.

All Git objects are identifiable by a 40-character SHA-1 hash, also known as the "object hash".

Here's an example of an object hash: `e88f7a929cd70b0274c4ea33b209c97fa845fdbc`. 

## Git Object Storage

Git objects are stored in the `.git/objects` directory. The path to an object is derived from its hash.

The path for the object with the hash `e88f7a929cd70b0274c4ea33b209c97fa845fdbc` would be:
```
.git/objects/e8/8f7a929cd70b0274c4ea33b209c97fa845fdbc
```

You'll see that the file isn't placed directly in the `.git/objects` directory. Instead, it's placed in a directory named with the first two characters of the object's hash. The remaining 38 characters are used as the file name.

Each Git object has its own format for storage. We'll look at how Blobs are stored in this stage, and we'll cover other objects in future stages. 

## Blob Object Storage

Each Git Blob is stored as a separate file in the `.git/objects` directory. The file contains a header and the contents of the blob object, compressed using Zlib.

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

## The cat-file command

In this stage, you'll read a blob from a git repository by reading its contents from the `.git/objects` directory.

You'll do this using the first of multiple ["plumbing" commands](https://git-scm.com/book/en/v2/Git-Internals-Plumbing-and-Porcelain) we'll encounter in this challenge: [`git cat-file`](https://git-scm.com/docs/git-cat-file).

`git cat-file` is used to view the type of an object, its size, and its content. Example usage:
```
$ git cat-file -p <blob_sha>
hello world # This is the contents of the blob
```

To implement this, you'll need to:

- Read the contents of the blob object file from the `.git/objects` directory
- Decompress the contents using Zlib
- Extract the actual "content" from the decompressed data
- Write the content to stdout

## Tests

The tester will first initialize a new git repository using your program, and then insert a blob with random contents into the `.git/objects` directory:
```
$ mkdir /tmp/test_dir && cd /tmp/test_dir
$ /path/to/your_program.sh init
$ echo "hello world" > test.txt # The tester will use a random string, not "hello world"
$ git hash-object -w test.txt
3b18e512dba79e4c8300dd08aeb37f8e728b8dad
```

After that, it'll run your program like this:
```
$ /path/to/your_program.sh cat-file -p 3b18e512dba79e4c8300dd08aeb37f8e728b8dad
hello world
```

The tester will verify that the output of your program matches the contents of the blob.

## Notes

- In many programming languages the default print function (like [`fmt.Println`](https://pkg.go.dev/fmt#example-Println)) will append a newline to the output. The output of `cat-file` must not contain a newline at the end, so you might need to use a different function to print the output.
- Keep in mind that Git uses [Zlib](https://en.wikipedia.org/wiki/Zlib) to compress objects. You can use Python's built-in [zlib](https://docs.python.org/3/library/zlib.html) library to read these compressed files.

## How to pass this stage

### 1. Write code to pass this stage

Head over to your editor / IDE and implement your solution.

If you want a quick look at what functions to use or how to structure your code, we recommend looking at [Code Examples](https://app.codecrafters.io/courses/git/stages/ic4/code-examples).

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
            - format `cat-file -p <object_sha>` where `<object_sha>`:
                - is a 40-char SHA-1 hash that represents a blob (Binary Large OBject) file
                - should be at `./.git/objects/<object_sha[:2]>/<object_sha[2:]`
    - output:
        - N/A
    - side effects:
        - if `<object_sha>` exists,
            - prints file `<object_sha>`'s contents w/o ending newline char
- PEDAC: Examples
    - `cat-file -p 3b18e512dba79e4c8300dd08aeb37f8e728b8dad`
- PEDAC: Data Structures And Algorithms
    - blob object anatomy (decompressed): `blob <size>\0<content>`
        - `\0`: a null byte
        - `<contents>`: contents of the file
    - if file at `./.git/objects/<object_sha[:2]>/<object_sha[2:]` doesn't exist,
        - throw error
    - open file `./.git/objects/<object_sha[:2]>/<object_sha[2:]` as `blob_fd`
    - decompress file `blob_fd` via `zlib` compression as `decompressed_blob`
    - find index of first occurrence of null byte `\0` in `decompressed_blob` as `null_pos`
    - print string `<decompressed_blob[null_pos:]>` to standard output
