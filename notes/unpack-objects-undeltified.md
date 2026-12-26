# Your Task

In this stage, you'll implement cloning a public repository from GitHub.

This is the last stage of the challenge, and probably the hardest across all of CodeCrafters!

We might split this into an extension with multiple stages in the future, but for now it's just one big stage.

We don't have detailed instructions for this stage, so you're all on your own here. A few pointers to get you started:

- [This forum post](https://forum.codecrafters.io/t/step-for-git-clone-implementing-the-git-protocol/4407) has some suggestions on how to incrementally implement this.
- You'll need to use Git's [Smart HTTP transfer protocol](https://www.git-scm.com/docs/http-protocol) for this.
- To know more about the protocol format, we recommend reading:
    - [gitprotocol-pack](https://git-scm.com/docs/gitprotocol-pack)
    - [gitformat-pack](https://git-scm.com/docs/gitformat-pack)
    - [Unpacking Git packfiles](https://codewords.recurse.com/issues/three/unpacking-git-packfiles)
    - [Sneaky git number encoding](https://medium.com/@concertdaw/sneaky-git-number-encoding-ddcc5db5329f)

# Tests

The tester will run your program like this:
```
$ /path/to/your_program.sh clone https://github.com/blah/blah <some_dir>
```

Your program must create `<some_dir>` and clone the given repository into it.

To verify your changes, the tester will:

- Check the contents of a random file
- Read commit object attributes from the `.git` directory


## How to pass this stage

### 1. Write code to pass this stage

Head over to your editor / IDE and implement your solution.

If you want a quick look at what functions to use or how to structure your code, we recommend looking at [Code Examples](https://app.codecrafters.io/courses/git/stages/mg6/code-examples).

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
        - `command`: string is `unpack-objects <path_to_packfile>`
    - output:
        - N/A
    - side effects:
        - TODO
    - questions
        - how to run `git pack-objects --depth=0` correctly in a Git project root directory to create a Packfile(s) at `./git/objects/pack/` ?
        - Git Packfile format (with no object deltas)?
        - how to test `unpack-objects` (undeltified) function locally?
        - follow part of `Git Internals` section's tutorial / walkthrough in book `Pro Git`?
        - bitwise & bit shift operators needed to parse + rebuild an unsigned integer from big-endian encoded bytes?
            - how to mask over / ignore / cut off irrelevant bits in a byte?
            - how to "append" or "add" the payload bits from 2 bytes to form a larger (unsigned) integer?
        - bit manipulation basics?
        - optional to read / parse accompanying Packfile `.idx` index file when finding the end positions of objects in the binary Packfile `.pack`?
        - when decompressing an object entry's compressed contents in a Packfile via `zlib`, how to know when to stop (i.e., at last index / position of compressed content of object)?
            - options:
                - use Packfile's accompanying `.idx`-suffixed index file
                - ??
        - how to extract / check certain bits in a Python bytes object?
            - e.g., bits 2-4 inclusive in the first byte of a Git object entry (header) in a Packfile
            - use bitmask to filter them out?
    - Git "loose objects" = how Git objects are normally stored (i.e., not in a Packfile)
    - `git unpack-objects` (undeltified) function / feature
        - read a `.pack` Git Packfile stored at dir `.git/objects/pack/`
        - recreate / inflate the packed Git objects under dir `.git/objects/`
        - Git Packfile (binary) format?
    - network byte order = big endian encoded byte
    - Git Packfile format
        - Packfile header field uses big-endian integers
        - Packfile object entries use little-endian variable-length integers
        - 2+ unlike binary integer encodings
        - used for pushing + pulling remote Git repos over the network
        - 3 sets of files per "Packfile":
            - `pack-*.idx` = index file for looking up objects in `.pack` file
            - `pack-*.pack` = pack file that contains compressed objects
            - `pack-*.rev` = ?
        - variable-length unsigned integer (bytes) encoding in Pack file object headers:
            - first byte:
                - = MSB (1 bit) + object type (3 bits) + size (4 bits)
                    - if MSB is 1 -> include next byte in int
                    - if MSB is 0 -> this byte is end of int
            - subsequent bytes (byte 2 or later):
                - = MSB (1 bit) + size (7 bits)
                    - if MSB is 1 -> include next byte in int
                    - if MSB is 0 -> this byte is end of int
            - if unsigned int is represented of 2+ bytes,
                - int = build it little-endian (i.e., MSB is leftmost bit) ?
        ```
        PACK header
            signature (PACK)    (4 Bytes)
            version             (4 Bytes)
            object count        (4 Bytes)
        object entry 1 (excludes deltified objects)
            object header       (variable-length Bytes)
                object type     (variable-length Bytes)
                length of inflated / uncompressed data
            compressed content  ?
        ...
        object entry N (excludes deltified objects)
            object header       (variable-length Bytes)
                object type     (variable-length Bytes)
                length of inflated / uncompressed data
            compressed content  ?
        Checksum trailer
            SHA-1 checksum      (20 Bytes)
        ```
    - Git Pack (file) IDX files
        - TODO
    - Git object types (by traits):
        ```
        Numeric Type | Git object | Packfile-specific
        -------------+------------+------------------
                   1 | Commit     | No
                   2 | Tree       | No
                   3 | Blob       | No
                   4 | Tag        | No
                   6 | OFS_DELTA  | Yes
                   7 | REF_DELTA  | Yes
        ```
    - Git object types + content patterns (header + body)
        - blobs (after Zlib decompression):
            ```
            blob <size>\0<content>
            ```
            - doesn't store its (the blog's) original file name
        - tree (after Zlib decompression):
            ```
            tree <size>\0
            <mode> <name>\0<20_byte_sha>
            <mode> <name>\0<20_byte_sha>
            ```
            - doesn't store its (the tree's) original dir / folder name
            - stores its direct children's (folder or file) names
        - commit (before Zlib compression):
            ```
            commit <size>\0tree <tree_sha>
            parent <parent_sha>
            author <name> <<email>> <timestamp> <timezone>
            committer <name> <<email>> <timestamp> <timezone>

            <commit message>
            ```
- PEDAC: Examples
    - TODO: add examples of previous command examples
- PEDAC: Data Structures And Algorithms
    - existing helper functions and code snippets (to use, update, or reference):
        - `write_tree_object(dir_path: string) -> hashmap`
            - rework to accept hashmap containing SHA1 hash + binary body content?
        - `create_blob_object(file_path: string) -> hashmap`
            - rework to accept hashmap containing SHA1 hash + binary body content?
        - `create_commit_object(tree_sha: string, message: string, commit_sha: string) -> string`
            - rework to accept hashmap containing SHA1 hash + binary body content?
    - new helper functions:
        - `big_endian_unsigned_int_from(bytes_array: bytes[]) -> integer`
            - used for reading integers from packfile header
            - unneeded
        - `git_object_type(packfile_object_byte_1: bytes) -> string`
            - e.g., returns `commit` if `packfile_object_byte_1[1:4]` is `0b001`
            - done
        - `create_git_object(type: string, hash: string, body: bytes) -> hashmap`
            - creates Git object of type, hash, with binary body contents under dir `./git/objects` if it doesn't exist yet
            - TODO
        - `parse_packfile_object_header(data: bytes, offset: integer) -> hashmap`
            - used for reading variable-length integers from packfile object entries
            - set hashmap `res` empty
            - go to position `offset` in file `packfile`
            - set integer `DATA_LEN` to length of `data`
            - set integer `bytes_count` to 0
            - set boolean `should_continue` to true
            - set bytes `varint_bytes` to empty bytes or 0?
            - while `offset` < `DATA_LEN` and `should_continue`,
                - set `curr_byte` to `data[offset:offset + 1]`
                - set integer `msb` to 1st bit in `curr_byte` converted to an int
                - set `should_continue` to true if `msb` is 1, else false (if it's 0)
                - if `bytes_count` is 0,
                    - set string `res["type"]` to `git_object_type(curr_byte)`
                    - set integer `payload_bits` to bits 4-8 inclusive in `curr_byte` converted to an int
                        - use bitwise `&` AND operator + bitmask to get it
                        - bitmask = 0's in positions to discard, 1's in positions to keep
                    - prepend (insert at start) `payload_bits` to `varint` with some bit shift / operators
                        - use:
                            - move `payload_bits` into right position via left shift bitwise operator + positions to move
                            - bitwise `|` OR operator to include payload bits into cumulative running `varint`
                - else
                    - set integer `payload_bits` to bits 2-8 inclusive in `curr_byte` converted to an int
                    - prepend (insert at start) `payload_bits` to `varint_bytes` with some bit shift / operators
                - increment `bytes_count` by 1
                - increment `offset` by 1
            - set integer `res["varint_bytes_count"]` to `bytes_count`
            - set integer `res["varint"]` to `varint_bytes` converted to an integer via little-endian byte encoding 
            - returns hashmap with 3 keys:
                - `type`: Git object type as string e.g., `commit`, `tree`, etc.
                - `varint`: full size of (uncompressed) Git object in bytes as an unsigned integer
                - `varint_bytes_count`: count of bytes that compose `varint`
                - `offset`: start position of next Git object entry or checksum trailer in Packfile
        - `parse_packfile_object_body(data: bytes, offset: integer, has_delta: boolean = false) -> hashmap`
            - used for reading variable-length integers from packfile object entries
            - go to position `offset` in file `packfile`
            - TODO
            - returns hashmap with 3 keys:
                - `type`: Git object type as string e.g., `commit`, `tree`, etc.
                - `size`: full size of (uncompressed) Git object in bytes as an unsigned integer
                - `bytes`: raw uncompressed bytes of compressed Git object
                - `offset`: start position of next Git object entry or checksum trailer in Packfile
        - `parse_packfile_undeltified(target_path: string) -> hashmap`
            - how to find end position of compressed Git object in Packfile file bytestream?
    - if `command` is `unpack-undeltified-objects <path_to_packfile>`,
        - TODO
