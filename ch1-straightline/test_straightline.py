import pytest
import sys
import os

sys.path.insert(0, os.path.dirname(__file__))

from straightline_ast import (
    Stm, CompoundStm, AssignStm, PrintStm,
    Exp, IdExp, NumExp, OpExp, EseqExp,
    ExpList, PairExpList, LastExpList,
)
from straightline_interp import maxargs, interp, interpStm, interpExp, Table


class TestASTConstruction:
    def test_num_exp(self):
        e = NumExp(42)
        assert e.num == 42

    def test_num_exp_zero(self):
        e = NumExp(0)
        assert e.num == 0

    def test_num_exp_negative(self):
        e = NumExp(-7)
        assert e.num == -7

    def test_id_exp(self):
        e = IdExp("x")
        assert e.id == "x"

    def test_op_exp_fields(self):
        e = OpExp(NumExp(1), OpExp.Plus, NumExp(2))
        assert isinstance(e.left, NumExp)
        assert e.oper == OpExp.Plus
        assert isinstance(e.right, NumExp)

    def test_op_exp_constants(self):
        assert OpExp.Plus == 1
        assert OpExp.Minus == 2
        assert OpExp.Times == 3
        assert OpExp.Div == 4

    def test_eseq_exp(self):
        s = AssignStm("x", NumExp(1))
        e = EseqExp(s, IdExp("x"))
        assert isinstance(e.stm, AssignStm)
        assert isinstance(e.exp, IdExp)

    def test_assign_stm(self):
        s = AssignStm("x", NumExp(1))
        assert s.id == "x"
        assert isinstance(s.exp, NumExp)

    def test_print_stm(self):
        s = PrintStm(LastExpList(NumExp(1)))
        assert isinstance(s.exps, LastExpList)

    def test_compound_stm(self):
        s1 = AssignStm("x", NumExp(1))
        s2 = PrintStm(LastExpList(IdExp("x")))
        c = CompoundStm(s1, s2)
        assert c.stm1 is s1
        assert c.stm2 is s2

    def test_pair_exp_list(self):
        p = PairExpList(NumExp(1), LastExpList(NumExp(2)))
        assert isinstance(p.head, NumExp)
        assert isinstance(p.tail, LastExpList)

    def test_last_exp_list(self):
        el = LastExpList(NumExp(1))
        assert isinstance(el.head, NumExp)

    def test_inheritance(self):
        assert issubclass(CompoundStm, Stm)
        assert issubclass(AssignStm, Stm)
        assert issubclass(PrintStm, Stm)
        assert issubclass(IdExp, Exp)
        assert issubclass(NumExp, Exp)
        assert issubclass(OpExp, Exp)
        assert issubclass(EseqExp, Exp)
        assert issubclass(PairExpList, ExpList)
        assert issubclass(LastExpList, ExpList)


class TestTable:
    def test_create_empty(self):
        t = Table()
        assert isinstance(t, Table)

    def test_update_returns_new_table(self):
        t = Table()
        t2 = t.update("x", 1)
        assert isinstance(t2, Table)
        assert t2 is not t

    def test_update_and_lookup_top(self):
        t = Table().update("x", 42)
        assert t.lookup("x") == 42

    def test_multiple_bindings_lookup_top(self):
        t = Table().update("x", 1).update("y", 2)
        assert t.lookup("y") == 2

    def test_multiple_bindings_lookup_deeper(self):
        t = Table().update("x", 1).update("y", 2)
        assert t.lookup("x") == 1

    def test_three_bindings_lookup_deepest(self):
        t = Table().update("x", 1).update("y", 2).update("z", 3)
        assert t.lookup("x") == 1

    def test_shadowing(self):
        t = Table().update("x", 1).update("x", 2)
        assert t.lookup("x") == 2

    def test_lookup_missing_key_raises(self):
        t = Table().update("x", 1)
        with pytest.raises(Exception):
            t.lookup("nonexistent")

    def test_empty_table_lookup_raises(self):
        with pytest.raises(Exception):
            Table().lookup("x")

    def test_update_value_zero(self):
        t = Table().update("x", 0)
        assert t.lookup("x") == 0

    def test_update_value_negative(self):
        t = Table().update("x", -5)
        assert t.lookup("x") == -5

    def test_update_preserves_immutability(self):
        t1 = Table().update("x", 1)
        t2 = t1.update("y", 2)
        assert t1.lookup("x") == 1
        with pytest.raises(Exception):
            t1.lookup("y")

    def test_many_bindings(self):
        t = Table()
        for i in range(10):
            t = t.update(f"v{i}", i * 10)
        for i in range(10):
            assert t.lookup(f"v{i}") == i * 10


class TestMaxArgs:
    def test_print_single_arg(self):
        prog = PrintStm(LastExpList(NumExp(1)))
        assert maxargs(prog) == 1

    def test_print_two_args(self):
        prog = PrintStm(PairExpList(NumExp(1), LastExpList(NumExp(2))))
        assert maxargs(prog) == 2

    def test_print_three_args(self):
        prog = PrintStm(
            PairExpList(NumExp(1), PairExpList(NumExp(2), LastExpList(NumExp(3))))
        )
        assert maxargs(prog) == 3

    def test_print_five_args(self):
        prog = PrintStm(
            PairExpList(NumExp(1),
            PairExpList(NumExp(2),
            PairExpList(NumExp(3),
            PairExpList(NumExp(4),
            LastExpList(NumExp(5))))))
        )
        assert maxargs(prog) == 5

    def test_no_print_assign_only(self):
        prog = AssignStm("x", NumExp(1))
        assert maxargs(prog) == 0

    def test_no_print_compound_assigns(self):
        prog = CompoundStm(
            AssignStm("x", NumExp(1)),
            AssignStm("y", NumExp(2)),
        )
        assert maxargs(prog) == 0

    def test_compound_takes_max(self):
        s1 = PrintStm(PairExpList(NumExp(1), LastExpList(NumExp(2))))
        s2 = PrintStm(LastExpList(NumExp(3)))
        prog = CompoundStm(s1, s2)
        assert maxargs(prog) == 2

    def test_compound_max_in_second(self):
        s1 = PrintStm(LastExpList(NumExp(1)))
        s2 = PrintStm(PairExpList(NumExp(2), LastExpList(NumExp(3))))
        prog = CompoundStm(s1, s2)
        assert maxargs(prog) == 2

    def test_nested_print_in_eseq(self):
        inner_print = PrintStm(
            PairExpList(NumExp(1), PairExpList(NumExp(2), LastExpList(NumExp(3))))
        )
        eseq = EseqExp(inner_print, NumExp(1))
        assign = AssignStm("x", eseq)
        outer_print = PrintStm(LastExpList(IdExp("x")))
        prog = CompoundStm(assign, outer_print)
        assert maxargs(prog) == 3

    def test_nested_print_in_print_arg(self):
        inner_print = PrintStm(
            PairExpList(NumExp(1), PairExpList(NumExp(2), LastExpList(NumExp(3))))
        )
        eseq = EseqExp(inner_print, NumExp(4))
        prog = PrintStm(LastExpList(eseq))
        assert maxargs(prog) == 3

    def test_maxargs_in_opexp(self):
        p1 = PrintStm(PairExpList(NumExp(1), LastExpList(NumExp(2))))
        e1 = EseqExp(p1, NumExp(3))
        p2 = PrintStm(
            PairExpList(NumExp(1), PairExpList(NumExp(2), LastExpList(NumExp(3))))
        )
        e2 = EseqExp(p2, NumExp(4))
        prog = AssignStm("x", OpExp(e1, OpExp.Plus, e2))
        assert maxargs(prog) == 3

    def test_num_exp_returns_zero(self):
        assert maxargs(NumExp(5)) == 0

    def test_id_exp_returns_zero(self):
        assert maxargs(IdExp("x")) == 0

    def test_opexp_no_print(self):
        prog = OpExp(NumExp(1), OpExp.Plus, NumExp(2))
        assert maxargs(prog) == 0

    def test_eseq_no_print(self):
        prog = EseqExp(AssignStm("x", NumExp(1)), IdExp("x"))
        assert maxargs(prog) == 0

    def test_last_exp_list_with_nested_print(self):
        inner = PrintStm(PairExpList(NumExp(1), LastExpList(NumExp(2))))
        eseq = EseqExp(inner, NumExp(3))
        prog = LastExpList(eseq)
        assert maxargs(prog) == 2

    def test_pair_exp_list_with_nested_print(self):
        inner = PrintStm(
            PairExpList(NumExp(1), PairExpList(NumExp(2), LastExpList(NumExp(3))))
        )
        eseq = EseqExp(inner, NumExp(4))
        prog = PairExpList(eseq, LastExpList(NumExp(5)))
        assert maxargs(prog) == 3

    def test_deeply_nested_compounds(self):
        prog = CompoundStm(
            PrintStm(LastExpList(NumExp(1))),
            CompoundStm(
                PrintStm(PairExpList(NumExp(2), LastExpList(NumExp(3)))),
                CompoundStm(
                    PrintStm(
                        PairExpList(
                            NumExp(4),
                            PairExpList(NumExp(5), LastExpList(NumExp(6))),
                        )
                    ),
                    AssignStm("x", NumExp(7)),
                ),
            ),
        )
        assert maxargs(prog) == 3

    def test_sample_program(self):
        prog = CompoundStm(
            AssignStm("a", OpExp(NumExp(5), OpExp.Plus, NumExp(3))),
            CompoundStm(
                AssignStm(
                    "b",
                    EseqExp(
                        PrintStm(
                            PairExpList(
                                IdExp("a"),
                                LastExpList(
                                    OpExp(IdExp("a"), OpExp.Minus, NumExp(1))
                                ),
                            )
                        ),
                        OpExp(NumExp(10), OpExp.Times, IdExp("a")),
                    ),
                ),
                PrintStm(LastExpList(IdExp("b"))),
            ),
        )
        assert maxargs(prog) == 2


class TestInterpExp:
    def test_num_exp(self):
        val, _ = interpExp(NumExp(42), Table())
        assert val == 42

    def test_num_exp_zero(self):
        val, _ = interpExp(NumExp(0), Table())
        assert val == 0

    def test_num_exp_negative(self):
        val, _ = interpExp(NumExp(-5), Table())
        assert val == -5

    def test_num_exp_large(self):
        val, _ = interpExp(NumExp(999999), Table())
        assert val == 999999

    def test_id_exp_lookup(self):
        t = Table().update("x", 10)
        val, _ = interpExp(IdExp("x"), t)
        assert val == 10

    def test_id_exp_returns_table_unchanged(self):
        t = Table().update("x", 10)
        _, t2 = interpExp(IdExp("x"), t)
        assert t2 is t

    def test_op_plus(self):
        val, _ = interpExp(OpExp(NumExp(3), OpExp.Plus, NumExp(4)), Table())
        assert val == 7

    def test_op_minus(self):
        val, _ = interpExp(OpExp(NumExp(10), OpExp.Minus, NumExp(3)), Table())
        assert val == 7

    def test_op_minus_negative_result(self):
        val, _ = interpExp(OpExp(NumExp(3), OpExp.Minus, NumExp(10)), Table())
        assert val == -7

    def test_op_times(self):
        val, _ = interpExp(OpExp(NumExp(6), OpExp.Times, NumExp(7)), Table())
        assert val == 42

    def test_op_times_by_zero(self):
        val, _ = interpExp(OpExp(NumExp(100), OpExp.Times, NumExp(0)), Table())
        assert val == 0

    def test_op_div(self):
        val, _ = interpExp(OpExp(NumExp(10), OpExp.Div, NumExp(2)), Table())
        assert val == 5.0

    def test_op_div_remainder(self):
        val, _ = interpExp(OpExp(NumExp(7), OpExp.Div, NumExp(2)), Table())
        assert val == 3.5

    def test_op_div_by_zero_raises(self):
        with pytest.raises(ZeroDivisionError):
            interpExp(OpExp(NumExp(1), OpExp.Div, NumExp(0)), Table())

    def test_op_nested_arithmetic(self):
        left = OpExp(NumExp(2), OpExp.Plus, NumExp(3))
        right = OpExp(NumExp(4), OpExp.Minus, NumExp(1))
        val, _ = interpExp(OpExp(left, OpExp.Times, right), Table())
        assert val == 15

    def test_op_deeply_nested(self):
        e = NumExp(1)
        for _ in range(5):
            e = OpExp(e, OpExp.Plus, NumExp(1))
        val, _ = interpExp(e, Table())
        assert val == 6

    def test_op_invalid_operator_raises(self):
        with pytest.raises(Exception):
            interpExp(OpExp(NumExp(1), 99, NumExp(2)), Table())

    def test_eseq_exp(self):
        stm = AssignStm("x", NumExp(5))
        exp = EseqExp(stm, IdExp("x"))
        val, _ = interpExp(exp, Table())
        assert val == 5

    def test_eseq_exp_compound_stm(self):
        stm = CompoundStm(
            AssignStm("x", NumExp(2)),
            AssignStm("y", NumExp(3)),
        )
        exp = EseqExp(stm, OpExp(IdExp("x"), OpExp.Plus, IdExp("y")))
        val, _ = interpExp(exp, Table())
        assert val == 5

    def test_eseq_updates_table(self):
        stm = AssignStm("x", NumExp(5))
        exp = EseqExp(stm, IdExp("x"))
        _, t = interpExp(exp, Table())
        assert t.lookup("x") == 5

    def test_last_exp_list(self):
        val, _ = interpExp(LastExpList(NumExp(7)), Table())
        assert val == 7

    def test_invalid_exp_raises(self):
        with pytest.raises(Exception):
            interpExp("not an exp", Table())

    def test_num_exp_preserves_table(self):
        t = Table().update("x", 1)
        _, t2 = interpExp(NumExp(42), t)
        assert t2 is t

    def test_op_preserves_table_without_side_effects(self):
        t = Table().update("x", 1)
        _, t2 = interpExp(OpExp(NumExp(1), OpExp.Plus, NumExp(2)), t)
        assert t2 is t


class TestInterpStm:
    def test_assign_creates_binding(self):
        t = interpStm(AssignStm("x", NumExp(42)), Table())
        assert t.lookup("x") == 42

    def test_assign_with_expression(self):
        t = interpStm(AssignStm("x", OpExp(NumExp(2), OpExp.Plus, NumExp(3))), Table())
        assert t.lookup("x") == 5

    def test_compound_sequences(self):
        prog = CompoundStm(
            AssignStm("x", NumExp(1)),
            AssignStm("y", NumExp(2)),
        )
        t = interpStm(prog, Table())
        assert t.lookup("y") == 2

    def test_compound_second_sees_first(self):
        prog = CompoundStm(
            AssignStm("x", NumExp(1)),
            AssignStm("x", OpExp(IdExp("x"), OpExp.Plus, NumExp(1))),
        )
        t = interpStm(prog, Table())
        assert t.lookup("x") == 2

    def test_compound_three_stmts_uses_earlier_bindings(self):
        prog = CompoundStm(
            AssignStm("x", NumExp(1)),
            CompoundStm(
                AssignStm("y", NumExp(2)),
                AssignStm("z", OpExp(IdExp("x"), OpExp.Plus, IdExp("y"))),
            ),
        )
        t = interpStm(prog, Table())
        assert t.lookup("z") == 3

    def test_print_single_arg(self, capsys):
        interpStm(PrintStm(LastExpList(NumExp(42))), Table())
        assert capsys.readouterr().out == "42\n"

    def test_print_two_args(self, capsys):
        prog = PrintStm(PairExpList(NumExp(1), LastExpList(NumExp(2))))
        interpStm(prog, Table())
        assert capsys.readouterr().out == "1 2\n"

    def test_print_three_args(self, capsys):
        prog = PrintStm(
            PairExpList(
                NumExp(1), PairExpList(NumExp(2), LastExpList(NumExp(3)))
            )
        )
        interpStm(prog, Table())
        assert capsys.readouterr().out == "1 2 3\n"

    def test_print_four_args(self, capsys):
        prog = PrintStm(
            PairExpList(
                NumExp(10),
                PairExpList(
                    NumExp(20),
                    PairExpList(NumExp(30), LastExpList(NumExp(40))),
                ),
            )
        )
        interpStm(prog, Table())
        assert capsys.readouterr().out == "10 20 30 40\n"

    def test_print_variable(self, capsys):
        t = Table().update("x", 99)
        interpStm(PrintStm(LastExpList(IdExp("x"))), t)
        assert capsys.readouterr().out == "99\n"

    def test_print_expression(self, capsys):
        prog = PrintStm(
            LastExpList(OpExp(NumExp(2), OpExp.Times, NumExp(3)))
        )
        interpStm(prog, Table())
        assert capsys.readouterr().out == "6\n"

    def test_print_returns_table(self):
        t = Table().update("x", 5)
        result = interpStm(PrintStm(LastExpList(IdExp("x"))), t)
        assert isinstance(result, Table)

    def test_print_with_eseq_arg(self, capsys):
        eseq = EseqExp(AssignStm("x", NumExp(7)), IdExp("x"))
        interpStm(PrintStm(LastExpList(eseq)), Table())
        assert capsys.readouterr().out == "7\n"

    def test_invalid_stm_raises(self):
        with pytest.raises(Exception):
            interpStm("not a stm", Table())


class TestInterp:
    def test_interp_stm(self, capsys):
        interp(PrintStm(LastExpList(NumExp(42))))
        assert capsys.readouterr().out == "42\n"

    def test_interp_exp_no_error(self):
        interp(NumExp(5))

    def test_interp_invalid_raises(self):
        with pytest.raises(Exception):
            interp("not valid")

    def test_sample_program(self, capsys):
        prog = CompoundStm(
            AssignStm("a", OpExp(NumExp(5), OpExp.Plus, NumExp(3))),
            CompoundStm(
                AssignStm(
                    "b",
                    EseqExp(
                        PrintStm(
                            PairExpList(
                                IdExp("a"),
                                LastExpList(
                                    OpExp(IdExp("a"), OpExp.Minus, NumExp(1))
                                ),
                            )
                        ),
                        OpExp(NumExp(10), OpExp.Times, IdExp("a")),
                    ),
                ),
                PrintStm(LastExpList(IdExp("b"))),
            ),
        )
        interp(prog)
        assert capsys.readouterr().out == "8 7\n80\n"


class TestIntegration:
    def test_eseq_in_print(self, capsys):
        prog = PrintStm(
            LastExpList(EseqExp(AssignStm("x", NumExp(5)), IdExp("x")))
        )
        interp(prog)
        assert capsys.readouterr().out == "5\n"

    def test_multiple_prints(self, capsys):
        prog = CompoundStm(
            PrintStm(LastExpList(NumExp(1))),
            PrintStm(LastExpList(NumExp(2))),
        )
        interp(prog)
        assert capsys.readouterr().out == "1\n2\n"

    def test_reassignment(self, capsys):
        prog = CompoundStm(
            AssignStm("x", NumExp(1)),
            CompoundStm(
                AssignStm("x", OpExp(IdExp("x"), OpExp.Plus, NumExp(1))),
                PrintStm(LastExpList(IdExp("x"))),
            ),
        )
        interp(prog)
        assert capsys.readouterr().out == "2\n"

    def test_chained_assignments(self, capsys):
        prog = CompoundStm(
            AssignStm("a", NumExp(1)),
            CompoundStm(
                AssignStm("b", OpExp(IdExp("a"), OpExp.Plus, NumExp(1))),
                CompoundStm(
                    AssignStm("c", OpExp(IdExp("b"), OpExp.Plus, NumExp(1))),
                    PrintStm(LastExpList(IdExp("c"))),
                ),
            ),
        )
        interp(prog)
        assert capsys.readouterr().out == "3\n"

    def test_print_computed_expression(self, capsys):
        prog = PrintStm(
            LastExpList(
                OpExp(
                    OpExp(NumExp(2), OpExp.Times, NumExp(3)),
                    OpExp.Plus,
                    NumExp(4),
                )
            )
        )
        interp(prog)
        assert capsys.readouterr().out == "10\n"

    def test_nested_eseq(self, capsys):
        inner_eseq = EseqExp(
            AssignStm("y", OpExp(IdExp("x"), OpExp.Plus, NumExp(1))),
            IdExp("y"),
        )
        outer_eseq = EseqExp(AssignStm("x", NumExp(1)), inner_eseq)
        prog = PrintStm(LastExpList(outer_eseq))
        interp(prog)
        assert capsys.readouterr().out == "2\n"

    def test_print_side_effecting_args(self, capsys):
        eseq1 = EseqExp(
            AssignStm("x", OpExp(IdExp("x"), OpExp.Plus, NumExp(1))),
            IdExp("x"),
        )
        eseq2 = EseqExp(
            AssignStm("x", OpExp(IdExp("x"), OpExp.Plus, NumExp(1))),
            IdExp("x"),
        )
        prog = CompoundStm(
            AssignStm("x", NumExp(1)),
            PrintStm(PairExpList(eseq1, LastExpList(eseq2))),
        )
        interp(prog)
        assert capsys.readouterr().out == "2 3\n"

    def test_all_operators_in_print(self, capsys):
        prog = PrintStm(
            PairExpList(
                OpExp(NumExp(2), OpExp.Plus, NumExp(3)),
                PairExpList(
                    OpExp(NumExp(10), OpExp.Minus, NumExp(3)),
                    PairExpList(
                        OpExp(NumExp(4), OpExp.Times, NumExp(5)),
                        LastExpList(OpExp(NumExp(20), OpExp.Div, NumExp(4))),
                    ),
                ),
            )
        )
        interp(prog)
        assert capsys.readouterr().out == "5 7 20 5.0\n"

    def test_assign_zero_and_print(self, capsys):
        prog = CompoundStm(
            AssignStm("x", NumExp(0)),
            PrintStm(LastExpList(IdExp("x"))),
        )
        interp(prog)
        assert capsys.readouterr().out == "0\n"

    def test_deeply_nested_compound(self, capsys):
        prog = CompoundStm(
            AssignStm("a", NumExp(1)),
            CompoundStm(
                AssignStm("b", NumExp(2)),
                CompoundStm(
                    AssignStm("c", NumExp(3)),
                    CompoundStm(
                        AssignStm("d", NumExp(4)),
                        PrintStm(
                            LastExpList(
                                OpExp(
                                    OpExp(
                                        OpExp(
                                            IdExp("a"),
                                            OpExp.Plus,
                                            IdExp("b"),
                                        ),
                                        OpExp.Plus,
                                        IdExp("c"),
                                    ),
                                    OpExp.Plus,
                                    IdExp("d"),
                                )
                            )
                        ),
                    ),
                ),
            ),
        )
        interp(prog)
        assert capsys.readouterr().out == "10\n"

    def test_eseq_side_effect_visible_after(self, capsys):
        prog = CompoundStm(
            AssignStm(
                "a",
                EseqExp(
                    AssignStm("side", NumExp(99)),
                    NumExp(1),
                ),
            ),
            PrintStm(
                PairExpList(IdExp("a"), LastExpList(IdExp("side")))
            ),
        )
        interp(prog)
        assert capsys.readouterr().out == "1 99\n"

    def test_print_negative_result(self, capsys):
        prog = PrintStm(
            LastExpList(OpExp(NumExp(3), OpExp.Minus, NumExp(10)))
        )
        interp(prog)
        assert capsys.readouterr().out == "-7\n"

    def test_single_assign_no_output(self, capsys):
        interp(AssignStm("x", NumExp(1)))
        assert capsys.readouterr().out == ""

    def test_compound_assigns_no_output(self, capsys):
        prog = CompoundStm(
            AssignStm("x", NumExp(1)),
            AssignStm("y", NumExp(2)),
        )
        interp(prog)
        assert capsys.readouterr().out == ""

    def test_print_in_eseq_produces_output(self, capsys):
        prog = AssignStm(
            "x",
            EseqExp(
                PrintStm(LastExpList(NumExp(42))),
                NumExp(1),
            ),
        )
        interp(prog)
        assert capsys.readouterr().out == "42\n"

    def test_multiple_eseq_prints(self, capsys):
        eseq1 = EseqExp(PrintStm(LastExpList(NumExp(1))), NumExp(10))
        eseq2 = EseqExp(PrintStm(LastExpList(NumExp(2))), NumExp(20))
        prog = PrintStm(PairExpList(eseq1, LastExpList(eseq2)))
        interp(prog)
        captured = capsys.readouterr().out
        assert captured == "1\n2\n10 20\n"

    def test_variable_used_in_own_reassignment(self, capsys):
        prog = CompoundStm(
            AssignStm("n", NumExp(10)),
            CompoundStm(
                AssignStm("n", OpExp(IdExp("n"), OpExp.Times, IdExp("n"))),
                PrintStm(LastExpList(IdExp("n"))),
            ),
        )
        interp(prog)
        assert capsys.readouterr().out == "100\n"
