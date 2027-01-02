# The Schaefers and the Basbagills

Frank Schaefer and Frances Basbagill were married in Columbus, Ohio, on 11 July 1928. This repository holds the history of the families of their four parents, and everything the history is built from.

**Read it here: <https://schaefergenealogy.com/>**

| | Born | Where | Ancestors found |
|---|---|---|---|
| Adam Schaefer | 1865 | Hof Sellenberg, Lower Franconia | 104 |
| Elisabeth Schneider | 1862 | Katzenbach, Palatinate | 62 |
| Joseph Basbagill | 1850 | Vescheim, Lorraine | 66 |
| Elizabeth Seberig | 1858 | Miltenberg, Lower Franconia | 78 |

Researched and compiled by **Martin J. Gallagher**, who also keeps these family trees: [Ancestry](https://www.ancestry.com/family-tree/tree/198177481/family), [Geneanet](https://gw.geneanet.org/martingallagher), [MyHeritage](https://www.myheritage.com/family-trees/gallagher/OYYV6OAJLMQTEFCJX5SGF7I3QKX34HI) and WikiTree ([Frank Schaefer](https://www.wikitree.com/wiki/Schaefer-4760), [Frances Basbagill](https://www.wikitree.com/wiki/Basbagill-1)).

## What is where

| Folder | What it holds |
|---|---|
| [`story/`](story) | The history in eight chapters |
| [`people/`](people) | One document for each person, ancestors and their brothers and sisters, in a folder for each of the four families |
| [`families/`](families) | One document for each couple, with their children |
| [`places/`](places) | One document for each village and town |
| [`records/`](records) | The church books, censuses, ship's lists and papers, by region. Each entry has its page or image number, a summary in English and a link |
| [`proof/`](proof) | How a step from a child to its parents is proved, and the argument for steps that are only probable, one family after another |
| [`leads/`](leads) | One document for each open question that somebody could follow |
| [`pictures/`](pictures) | The pictures, with their makers and licences in [`pictures/README.md`](pictures/README.md) |
| [`documents/`](documents) | The history as Word files, to print |
| [`site/`](site), [`tools/`](tools) | The look of the website and the program that builds it |

## How the documents are written

Each document starts with a few lines of facts between two `---`. Below them is ordinary text.

- `{MIL-3216.3}` points to entry 3 in the document `records/lower-franconia/MIL-3216.md`.
- `[Documented]` means that a record of the time says so. `[Probable]` means that several records fit together, but no single one says so outright. `[Tradition]` means that the family has handed it down. `[Open]` means that it is a lead, or that the records disagree.
- `number: 6` is a person's place in one of the four families. Number 1 is the one whose family it is, a father has twice his child's number, and a mother has one more.
- `sibling_of:` names the ancestor whose brother or sister a person is, and `half: yes` marks one who shared only a father or a mother. A family's document lists all the children in `children:` and half-brothers and half-sisters in `half:`. Children known only without a name, or only from a mention, stay in `also:`. Every brother and sister with a page has at least one record, and `check.py` makes sure of it.
- `@photo:`, `@pair:` and `@chart:` set a picture or a chart into the story.

Pages of church registers are not copied here, because the archives do not allow it. The links lead to the pages themselves. Matricula and the Moselle and Bohemian archives are free. Archion and Ancestry charge.

The history ends with Frank and Frances and their children. The husbands and wives of the children are not named, nor is anyone after them. No living person is described here, apart from the compiler, who is named, and one daughter of Frank and Frances, who is named with the year of her birth and whose memories of her parents are quoted.

## To change something

Edit the document, then run

```sh
python3 tools/check.py          # do the documents agree with one another?
python3 tools/build.py          # build the site into _site
python3 tools/check.py _site    # does every link lead somewhere?
```

Python 3.9 or later is all that is needed. GitHub does the same after every change to `main` and publishes the site.

## Using the pictures and the text

Each picture has its own licence, and some may not be used commercially. They are listed in [`pictures/README.md`](pictures/README.md). Map data is from [OpenStreetMap](https://www.openstreetmap.org/copyright) contributors, under the ODbL, and from [Natural Earth](https://www.naturalearthdata.com/). The typefaces are Vollkorn, Gidole, Overpass and UnifrakturCook, all under the SIL Open Font License.
