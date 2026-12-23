"""Tests for the definition and its verifiers. Run with: uv run pytest"""

import re
import unittest
from pathlib import Path

from text_classification import (
    AllowedClasses,
    AllowedRelation,
    AnnotationSchema,
    Class,
    DirectedRelation,
    Document,
    Entity,
    Field,
    Label,
    Span,
    UndirectedRelation,
    verify_annotation,
    verify_schema,
)


def cls(name, parent=None, fields=()):
    return Class(name, f"Definition of {name}.", parent, tuple(fields))


def relation(source, target, directed, class_type, classes):
    return AllowedRelation(source, target, directed, AllowedClasses(class_type, classes))


sport, politics, danish, german = map(cls, ("sport", "politics", "danish", "german"))
possible, rejected = map(cls, ("possible", "rejected"))
certainty = Field("certainty", AllowedClasses("multi-class", (possible, rejected)), required=False)
person, place = cls("person", fields=[certainty]), cls("place")
city = cls("city", place)
lives_in, born_in, married_to = map(cls, ("lives_in", "born_in", "married_to"))

THINGS = AllowedClasses("multi-class", (person, place))
LIVES = relation(person, place, True, "multi-label", (lives_in, born_in))
MARRIED = relation(person, person, False, "binary", (married_to,))
SCHEMA = AnnotationSchema(
    documents=(
        AllowedClasses("multi-label", (sport, politics)),
        AllowedClasses("multi-class", (danish, german)),
    ),
    entities=(THINGS,),
    relations=(LIVES, MARRIED),
)

DOC = Document("d1", "Anna and Peter live in Aarhus.")
ANNA, PETER, AARHUS = (Entity(Span(DOC, *at)) for at in ((0, 4), (9, 14), (23, 29)))
LABELLED = {Label(ANNA, person), Label(PETER, person), Label(AARHUS, city)}


class Case(unittest.TestCase):
    def assertProblem(self, problems, text):
        self.assertEqual(len(problems), 1, problems)
        self.assertIn(text, problems[0])


class Definition(Case):
    def test_rejects_objects_that_are_wrong_in_themselves(self):
        wrong = {
            "empty span": lambda: Span(DOC, 3, 3),
            "entity number zero": lambda: Entity(Span(DOC, 0, 4), 0),
            "relation between spans": lambda: DirectedRelation(Span(DOC, 0, 4), Span(DOC, 9, 14)),
            "span outside the text": lambda: Span(DOC, 0, 99),
            "entity to document": lambda: DirectedRelation(ANNA, DOC),
            "different documents": lambda: DirectedRelation(
                ANNA, Entity(Span(Document("d2", "x"), 0, 1))
            ),
            "relation to itself": lambda: UndirectedRelation.between(ANNA, ANNA),
            "binary with two classes": lambda: AllowedClasses("binary", (sport, politics)),
            "class with its ancestor": lambda: AllowedClasses("multi-label", (place, city)),
            "binary required": lambda: Field(
                "f", AllowedClasses("binary", (sport,)), required=True
            ),
            "value with fields": lambda: Field(
                "f", AllowedClasses("binary", (person,)), required=False
            ),
            "label on a span": lambda: Label(Span(DOC, 0, 4), person),
            "field not on the class": lambda: Label(
                AARHUS, place, frozenset({(certainty, possible)})
            ),
            "two values": lambda: Label(
                ANNA, person, frozenset({(certainty, possible), (certainty, rejected)})
            ),
        }
        for name, make in wrong.items():
            with self.subTest(name), self.assertRaises(ValueError):
                make()

    def test_required_field(self):
        kind = Field("kind", AllowedClasses("multi-label", (sport, politics)), required=True)
        club = cls("club", fields=[kind])
        with self.assertRaises(ValueError):
            Label(ANNA, club)
        Label(ANNA, club, frozenset({(kind, sport), (kind, politics)}))

    def test_number_and_text(self):
        height = Field("height_m", "number", required=True)
        form = Field("form", "text", required=False)
        mound = cls("mound", fields=[height, form])
        schema = AnnotationSchema(entities=(AllowedClasses("binary", (mound,)),))
        for values in ({(height, 1.5)}, {(height, 0), (form, "round")}):
            with self.subTest(values=values):
                label = Label(ANNA, mound, frozenset(values))
                self.assertEqual(verify_annotation({label}, schema), [])
        wrong = {
            "required number missing": {(form, "round")},
            "text as number": {(height, "1.5")},
            "boolean as number": {(height, True)},
            "infinite": {(height, float("inf"))},
            "class as number": {(height, sport)},
            "two numbers": {(height, 1), (height, 2)},
            "number as text": {(height, 1), (form, 2)},
            "blank text": {(height, 1), (form, " ")},
        }
        for name, values in wrong.items():
            with self.subTest(name), self.assertRaises(ValueError):
                Label(ANNA, mound, frozenset(values))
        with self.assertRaises(ValueError):
            Label(ANNA, person, frozenset({(certainty, "possible")}))
        with self.assertRaises(ValueError):
            Field("f", "date", required=False)

    def test_value_whose_descendant_has_fields(self):
        level = cls("level")
        field = Field("f", AllowedClasses("multi-class", (level,)), required=False)
        thing, special = cls("thing", fields=[field]), cls("special", level, [certainty])
        Label(ANNA, thing, frozenset({(field, level)}))
        with self.assertRaises(ValueError):
            Label(ANNA, thing, frozenset({(field, special)}))


class Schema(Case):
    def test_valid(self):
        self.assertEqual(verify_schema(SCHEMA), [])
        self.assertEqual(verify_schema(AnnotationSchema()), [])

    def test_two_classes_with_the_same_name(self):
        other = Class("person", "Something else.")
        schema = AnnotationSchema(
            documents=(AllowedClasses("binary", (other,)),), entities=(THINGS,)
        )
        self.assertProblem(verify_schema(schema), "named person")

    def test_same_name_among_field_values(self):
        other = Class("possible", "Something else.")
        schema = AnnotationSchema(
            documents=(AllowedClasses("binary", (other,)),), entities=(THINGS,)
        )
        self.assertProblem(verify_schema(schema), "named possible")

    def test_missing_definition(self):
        schema = AnnotationSchema(entities=(AllowedClasses("binary", (Class("x", " "),)),))
        self.assertProblem(verify_schema(schema), "no definition")

    def test_class_on_two_lines(self):
        schema = AnnotationSchema(entities=(THINGS, AllowedClasses("binary", (city,))))
        self.assertProblem(verify_schema(schema), "two lines in entities")

    def test_relation_class_may_connect_different_things(self):
        to_person = relation(person, person, True, "binary", (lives_in,))
        self.assertEqual(
            verify_schema(AnnotationSchema(entities=(THINGS,), relations=(LIVES, to_person))), []
        )

    def test_relation_class_on_two_lines_that_connect_the_same(self):
        to_city = relation(person, city, True, "binary", (lives_in,))
        schema = AnnotationSchema(entities=(THINGS,), relations=(LIVES, to_city))
        self.assertProblem(verify_schema(schema), "two lines in relations")

    def test_undirected_lines_overlap_when_swapped(self):
        near = cls("near")
        lines = (
            relation(person, place, False, "binary", (near,)),
            relation(place, person, False, "binary", (near,)),
        )
        schema = AnnotationSchema(entities=(THINGS,), relations=lines)
        self.assertProblem(verify_schema(schema), "two lines in relations")

    def test_relation_ends_must_be_allowed_on_the_same_kind_of_unit(self):
        for source, target in ((person, cls("unknown")), (person, sport)):
            with self.subTest(target.name):
                schema = AnnotationSchema(
                    documents=(AllowedClasses("binary", (sport,)),),
                    entities=(THINGS,),
                    relations=(relation(source, target, True, "binary", (lives_in,)),),
                )
                self.assertProblem(verify_schema(schema), "both ends")


class Annotation(Case):
    def verify(self, *labels, entities=LABELLED):
        return verify_annotation({*entities, *labels}, SCHEMA)

    def test_valid(self):
        self.assertEqual(verify_annotation(set(), SCHEMA), [])
        problems = self.verify(
            Label(DOC, sport),
            Label(DOC, politics),
            Label(DOC, danish),
            Label(DirectedRelation(ANNA, AARHUS), lives_in),
            Label(DirectedRelation(ANNA, AARHUS), born_in),
            Label(UndirectedRelation.between(PETER, ANNA), married_to),
        )
        self.assertEqual(problems, [])

    def test_class_on_the_wrong_kind_of_unit(self):
        self.assertProblem(self.verify(Label(DOC, person)), "not allowed on a Document")
        self.assertProblem(
            self.verify(Label(Entity(Span(DOC, 5, 8)), sport)), "not allowed on an Entity"
        )
        self.assertProblem(
            self.verify(Label(DirectedRelation(ANNA, AARHUS), sport)), "not allowed on a Relation"
        )

    def test_relation_the_wrong_way_round(self):
        self.assertProblem(
            self.verify(Label(DirectedRelation(AARHUS, ANNA), lives_in)), "person → place"
        )

    def test_wrong_direction(self):
        self.assertProblem(
            self.verify(Label(UndirectedRelation.between(ANNA, AARHUS), lives_in)),
            "needs a DirectedRelation",
        )
        self.assertProblem(
            self.verify(Label(DirectedRelation(ANNA, PETER), married_to)),
            "needs an UndirectedRelation",
        )

    def test_relation_to_an_entity_without_a_label(self):
        entities = {Label(ANNA, person)}
        self.assertProblem(
            self.verify(Label(DirectedRelation(ANNA, AARHUS), lives_in), entities=entities),
            "person → place",
        )

    def test_two_classes_from_a_multi_class_line(self):
        self.assertProblem(self.verify(Label(DOC, danish), Label(DOC, german)), "allows one Class")

    def test_class_implied_by_another(self):
        schema = AnnotationSchema(entities=(AllowedClasses("multi-label", (place,)),))
        problems = verify_annotation({Label(AARHUS, place), Label(AARHUS, city)}, schema)
        self.assertProblem(problems, "implies")

    def test_two_things_in_one_span(self):
        event, wreck, concerns = map(cls, ("event", "wreck", "concerns"))
        schema = AnnotationSchema(
            entities=(AllowedClasses("multi-class", (event, wreck)),),
            relations=(relation(event, wreck, True, "binary", (concerns,)),),
        )
        span = Span(Document("d2", "Ran aground."), 0, 11)
        one, two = Entity(span), Entity(span, 2)
        link = Label(DirectedRelation(one, two), concerns)
        self.assertEqual(
            verify_annotation({Label(one, event), Label(two, wreck), link}, schema), []
        )
        self.assertProblem(
            verify_annotation({Label(one, event), Label(one, wreck)}, schema), "allows one Class"
        )

    def test_same_id_with_different_texts(self):
        self.assertProblem(self.verify(Label(Document("d1", "Other."), sport)), "different texts")

    def test_invalid_schema_is_refused(self):
        with self.assertRaises(ValueError):
            verify_annotation(set(), AnnotationSchema(entities=(THINGS, THINGS)))


class Documentation(unittest.TestCase):
    def test_example_in_readme_runs(self):
        text = (Path(__file__).parents[1] / "README.md").read_text(encoding="utf-8")
        blocks = re.findall(r"```python\n(.*?)```", text, re.S)
        self.assertEqual(len(blocks), 1)
        exec(blocks[0], {})


if __name__ == "__main__":
    unittest.main()
