"""Fictional student bylines for the MRU Student Now demonstration."""
ARTICLES = [
    ('data-modelling', 'Introduction to Data Modelling', 'Computer Science',
     'Entities, attributes, business rules and identifiers explained with examples.', 'Leo Okonkwo', 'leo_okonkwo', '''
Data modelling is the process of describing the information a system needs and the relationships between that information. It helps us design a database before writing SQL.

## 1. Entities and relationships

| Term | Meaning | Example |
|---|---|---|
| Entity type | Collection of similar entities | Student |
| Entity instance | One occurrence of an entity type | Student 101 |
| Relationship | Association between entities | Student enrols in Course |
| Attribute | Property of an entity or relationship | Student email |

An entity type often becomes a table, while an instance becomes a row. A relationship type describes the kind of association; an instance is a particular association.

## 2. Business rules

Business rules describe or constrain a business. They should state **what** must be true rather than how the software implements it.

Example: Each tutoring booking must belong to one student. This is precise, atomic and understandable to the users of a tutoring system.

Good rules are declarative, precise, atomic, consistent, expressible in natural language, distinct and business-oriented. Data names should likewise be readable, meaningful, unique and consistent.

## 3. Types of attributes

| Classification | Explanation | Example |
|---|---|---|
| Required | Must have a value | Student ID |
| Optional | May be absent | Middle name |
| Simple | Not divided into meaningful components | Age |
| Composite | Contains meaningful components | Address |
| Single-valued | One value per instance | Date of birth |
| Multivalued | Can have several values | Employee skills |
| Stored | Recorded directly | Start date |
| Derived | Calculated from other values | Years employed |

## 4. Identifiers and entity integrity

An identifier is an attribute or combination of attributes that uniquely identifies an entity instance. A candidate identifier is one that could be chosen for this purpose. Prefer stable, non-null identifiers; avoid encoding business meaning in an identifier unnecessarily. A simple artificial key may be preferable to a long composite identifier.

Entity integrity requires that each row has a unique, non-null primary key.

## 5. Strong and weak entities

A strong entity has its own identifier. A weak entity depends on an identifying owner and has only a partial identifier of its own. For example, an employee's dependent may be identified by employee ID together with a dependent identifier. The identifying relationship connects them.

```text
EMPLOYEE (EmployeeID)
    |
    | identifying relationship
    v
DEPENDENT (EmployeeID, DependentID)
```

## Key takeaway

Choose meaningful singular entity names, define what counts as an instance, and establish business rules before creating tables. Consider how entities are created, changed or removed, and what history should be retained.

*Adapted from student notes: 2: Data Modelling, September 28, 2026. Examples are illustrative.*
'''),
    ('relational-modelling', 'Relational Databases, Keys and SQL Joins', 'Computer Science',
     'Learn relational tables, integrity rules, functional dependencies and joins.', 'Leo Okonkwo', 'leo_okonkwo', '''
The relational model represents data logically through relations (tables). Each row is a tuple, each column represents an attribute, and a column's domain describes its permitted values.

## 1. Characteristics of relational tables

A table has distinct column names, one value at each row-column intersection and consistent attribute domains. Row and column ordering is not part of the logical relation. Each row must be uniquely identifiable.

## 2. Types of keys

| Key | Purpose |
|---|---|
| Primary | Selected candidate key identifying a row |
| Candidate | Minimal combination that uniquely identifies a row |
| Superkey | Any combination that uniquely identifies a row, possibly with extra attributes |
| Composite | Key containing two or more attributes |
| Foreign | References an eligible unique key in a related table |
| Secondary | Used for retrieval rather than necessarily unique identification |

## 3. Integrity rules

**Entity integrity:** every primary key must be unique and no component may be NULL.

**Referential integrity:** a non-null foreign key must match an existing referenced key. A nullable foreign key may represent an optional association. Referential actions determine what happens when referenced rows are updated or deleted.

For example, a student may have no assigned tutor, but an assigned tutor ID must reference a tutor that exists.

## 4. Functional dependencies

A functional dependency exists when the value of one attribute or group of attributes determines another. In `StudentID → StudentName`, StudentID is the determinant and StudentName is dependent on it. Dependencies help us identify appropriate table structures.

## 5. Conceptual, logical and physical schemas

| Level | Focus |
|---|---|
| Conceptual | Business entities and relationships |
| Logical | Attributes, keys and table structures |
| Physical | Implementation, storage and access |

## 6. Joining tables

Consider these example tables:

**Users**

| id | username |
|---|---|
| 1 | leo_okonkwo |
| 2 | jordan_hale |
| 3 | sofia_alvarez |

**Listings**

| id | user_id | title |
|---|---|---|
| 10 | 1 | SQL tutoring |
| 11 | 2 | Calculus session |

An inner join returns matching records only:

```sql
SELECT u.username, l.title
FROM users AS u
INNER JOIN listings AS l
    ON u.id = l.user_id;
```

A left outer join retains every user, including users without listings:

```sql
SELECT u.username, l.title
FROM users AS u
LEFT JOIN listings AS l
    ON u.id = l.user_id;
```

Sofia appears with a NULL listing title in the second result. A natural join matches common column names automatically; explicit join conditions are often clearer.

## Key takeaway

Keys identify records, integrity constraints prevent invalid references, and joins combine related information. These principles underpin coherent database design.

*Adapted from student notes: 3: Relational Modeling, October 19, 2026. SQL examples are illustrative; terminology has been clarified.*
'''),
    ('assembly-basics', 'Motorola 68000 Assembly Language Basics', 'Programming',
     'A beginner guide to source fields, assembler directives and addressing modes.', 'Jordan Hale', 'jordan_hale', '''
The Motorola 68000 uses a line-oriented assembly language. A source line can contain a label, opcode, operands and a comment.

```asm
start:  move.w #18,d0    ; load a value
```

Labels identify locations or constants. Use meaningful names and consistent capitalization; the Devpac environment discussed in the notes treats labels as case-sensitive. Comments can explain the purpose of a block of instructions.

## 1. Assembly time vs. runtime

Assembly time is when source code is translated into machine code. Runtime is when the CPU executes instructions. Assembler directives tell the assembler how to arrange data or define constants; they are not CPU instructions.

## 2. Data sizes and directives

| Suffix | Size |
|---|---|
| .b | 8-bit byte |
| .w | 16-bit word |
| .l | 32-bit longword |

| Directive | Purpose | Example |
|---|---|---|
| dc | Define initialized constants | `dc.w 10,20` |
| ds | Reserve storage | `ds.l 10` |
| dcb | Define repeated initialized data | `dcb.b 8,0` |
| even | Align the next location to an even address | `even` |
| equ | Define an assembly-time constant | `size equ 10` |

`ds.l 10` reserves 40 bytes. Do not rely on reserved storage being zeroed in every assembler or section. Use explicit initialization where required.

## 3. Integer literals

| Literal | Base | Decimal value |
|---|---|---|
| `%10010` | Binary | 18 |
| `@22` | Octal (Devpac notation) | 18 |
| `$12` | Hexadecimal | 18 |
| `18` | Decimal | 18 |

## 4. Addressing modes

```asm
move.w d1,d0       ; register direct
move.w #18,d0      ; immediate
move.w $1000,d0    ; absolute
move.w (a0),d0     ; register indirect
```

Register direct uses the register contents. Immediate uses the literal operand. Absolute accesses a specified memory address. Register indirect accesses memory at the address held in an address register.

## 5. Alignment and runtime errors

On the original 68000, words and longwords must start at even addresses. The `even` directive can insert padding when needed. An address error can result from an odd-address word access; a bus error can result from an invalid or unsuccessful bus access.

Keep data outside the executable path so the CPU does not interpret data as instructions. A program must branch around or terminate before inline data.

## Key takeaway

Understand the difference between assembler directives and CPU instructions, choose the correct operand size, and keep track of whether an operand represents a value or an address.

*Adapted from Chapter 4: Assembly Language Basics, February 9, 2026. Minor technical clarifications added.*
'''),
    ('assembly-branching', 'Branching and Condition Codes in M68000', 'Programming',
     'Understand the program counter, signed and unsigned comparisons, and conditional branches.', 'Jordan Hale', 'jordan_hale', '''
Programs combine statements, decisions, loops and subprogram calls. Branch instructions implement decisions and loops by changing the normal sequential flow of instructions.

## 1. The program counter

The program counter (PC) tracks instruction execution. Normally execution continues to the following instruction; a branch redirects execution to a different address.

`bra label` branches unconditionally. `jmp label` also transfers control unconditionally, using an effective address. Conditional branches transfer control only when a condition is satisfied. Unlike `jsr` and `rts`, ordinary branches do not automatically establish a return address.

## 2. Condition code flags

| Flag | Meaning |
|---|---|
| N | Negative result |
| Z | Zero result |
| V | Signed overflow |
| C | Carry or borrow, depending on operation |

`cmp.w d1,d0` sets condition codes as though subtracting D1 from D0, without storing the subtraction result.

## 3. Unsigned branches

| Instruction | Condition | Flags |
|---|---|---|
| beq | Equal | Z=1 |
| bne | Not equal | Z=0 |
| bhi | Higher | C=0 and Z=0 |
| blo / bcs | Lower | C=1 |
| bhs / bcc | Higher or same | C=0 |
| bls | Lower or same | C=1 or Z=1 |

## 4. Signed branches

| Instruction | Condition | Flags |
|---|---|---|
| bgt | Greater than | Z=0 and N=V |
| blt | Less than | N≠V |
| bge | Greater or equal | N=V |
| ble | Less or equal | Z=1 or N≠V |
| bmi / bpl | Minus / plus | N=1 / N=0 |
| bvs / bvc | Overflow set / clear | V=1 / V=0 |

The signed branch conditions account for signed overflow; unsigned comparisons use carry and zero. Equality branches work for either interpretation.

## 5. Example: if/else

High-level pseudocode:

```text
if d0 >= d1:
    d0 = d0 + d1
else:
    d0 = d0 - d1
```

Equivalent signed comparison in assembly:

```asm
        cmp.l d1,d0
        bge add_values
        sub.l d1,d0
        bra done
add_values:
        add.l d1,d0
done:
        nop
```

If D0 is 8 and D1 is 3, the result is 11. If D0 is 2 and D1 is 3, the result is -1.

## Key takeaway

Use signed branches for signed data and unsigned branches for unsigned data. Ensure the instruction setting the condition codes corresponds to the comparison you intend to make.

*Adapted from Chapter 5.1: Branching, February 12, 2026. Corrections: BHI is strictly higher; BLS uses C=1 or Z=1; BPL and BVC are the correct mnemonics.*
'''),
    ('n52-oil', 'How to Change the Oil on a BMW N52', 'Automotive',
     'A practical beginner guide to oil and filter replacement on an N52-powered BMW.', 'Leo Okonkwo', 'leo_okonkwo', '''
The N52 is BMW's naturally aspirated inline-six engine. Routine oil and filter replacement is a useful maintenance skill for owners of cars such as the E90 325i and 328i.

## Tools and supplies

- Engine oil meeting the approval and viscosity specified for your vehicle.
- Correct cartridge filter, replacement O-rings and drain-plug seal.
- Filter-cap socket (commonly 36 mm), drain-plug socket, torque wrench and drain pan.
- Gloves, eye protection, wheel chocks and rated ramps or jack stands if lifting is necessary.

Many E90 N52 models take approximately 6.5 litres with a filter change; verify your exact model before filling.

## Procedure

1. Park on a firm level surface. Allow hot components and oil to cool enough to handle safely. Apply the parking brake and chock the wheels. Never work beneath a vehicle supported only by a jack.
2. Open the oil filler cap. Access the drain plug and position a sufficiently large drain pan. Loosen the filter housing cap with the appropriate tool, then remove the sump drain plug and allow the oil to drain.
3. Replace the old cartridge and supplied O-rings. Remove old seals, lubricate the new seals with clean engine oil and seat them in their correct grooves.
4. Install the filter cap and drain plug with the new sealing washer. Tighten to the manufacturer's specifications for your exact vehicle and components. Do not overtighten the plastic cap.
5. Lower the car to level ground and refill with the correct amount of approved oil. Refit the filler cap.
6. Start the engine, check for oil-pressure warnings and inspect for leaks. Shut off immediately if an oil-pressure warning persists. Check the oil level using the vehicle's electronic measurement procedure and adjust carefully; do not overfill.
7. Reset the oil service reminder only after completing the service. Take used oil and the filter to an approved recycling facility.

## Common mistakes

Avoid using the wrong filter, leaving old O-rings installed, cross-threading the drain plug, or assuming every N52 application has the same capacity. If you cannot safely lift the car, use a workshop.

## References

- [BMW E90 N52 engine oil service instructions](https://charm.li/BMW/2006/325i%20Sedan%20%28E90%29%20L6-3.0L%20%28N52%29/Repair%20and%20Diagnosis/Maintenance/Fluids/Engine%20Oil/Service%20and%20Repair/Engine%20Oil%20Service/)
- [BMW E90 330i N52 oil capacity](https://charm.li/BMW/2006/330i%20Sedan%20%28E90%29%20L6-3.0L%20%28N52%29/Repair%20and%20Diagnosis/Maintenance/Fluids/Engine%20Oil/Specifications/Capacity%20Specifications/)
'''),
    ('skincare', 'Glycolic Acid vs. Salicylic Acid: My Skincare Routine', 'Lifestyle',
     'A fictional student opinion on simplifying a skincare routine and avoiding over-exfoliation.', 'Sofia Alvarez', 'sofia_alvarez', '''
**Fictional demo opinion article.** Sofia is a sample account; the following is an invented personal narrative, not an actual testimonial or medical evidence.

## Why I simplified my routine

In this fictional account, I used to think more skincare products meant better results. Eventually I decided to focus on a gentle cleanser, moisturizer, sunscreen and introducing exfoliating products slowly rather than using everything at once.

## Glycolic acid and salicylic acid

Glycolic acid is an alpha hydroxy acid (AHA) that exfoliates the skin surface. Salicylic acid is a beta hydroxy acid (BHA) used in acne products to help unclog pores. Both can irritate skin, particularly when used together too often.

## My imagined routine

| Morning | Evening |
|---|---|
| Gentle cleanser | Gentle cleanser |
| Moisturizer | One appropriate exfoliating product on selected nights |
| Broad-spectrum SPF 30+ sunscreen | Moisturizer |

I would introduce one product at a time, follow its label, and use rest nights without exfoliating acids. I would not assume that using both acids together would speed up improvement.

## What changed in this fictional story

Over several weeks, my skin appeared calmer and I had fewer clogged pores. I liked the simpler routine because it was easier to follow. This is an invented outcome, not proof that either ingredient will clear someone else's acne.

## Final thoughts

Acne varies from person to person. Stop irritating products if significant burning or irritation occurs, and consult a healthcare professional for persistent, painful or scarring acne. A consistent, tolerable routine is more important than using lots of active ingredients.
'''),
]
