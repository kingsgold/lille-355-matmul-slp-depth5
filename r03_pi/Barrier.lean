import Init

/- A conditional separated-block rank bound. The verified matrix data supply
   the hypotheses; in particular we do NOT assume additivity of tensor rank. -/
namespace Barrier

structure Data (V : Type) where
  zero : V
  add : V → V → V
  left : ∀ x, add zero x = x
  right : ∀ x, add x zero = x
  assoc : ∀ x y z, add (add x y) z = add x (add y z)
  exchange : ∀ x y z, add x (add y z) = add y (add x z)
  localAt : Nat → V → Prop
  pencil : V → Prop
  pZero : pencil zero
  pAdd : ∀ x y, pencil x → pencil y → pencil (add x y)

variable {V : Type} (D : Data V)

def total : List V → V
  | [] => D.zero
  | v::vs => D.add v (total vs)

def Allowed (x : V) := (∃ i, D.localAt i x) ∨ D.pencil x

-- Collapse every exceptional term into one vector before choosing the projections.
theorem collapse (xs : List V) (ok : ∀ x ∈ xs, Allowed D x) :
    ∃ (ls : List (Nat × V)) (e : V) (fee : Nat),
      (∀ p ∈ ls, D.localAt p.1 p.2) ∧ D.pencil e ∧
      (fee = 0 → e = D.zero) ∧ ls.length + fee ≤ xs.length ∧
      total D xs = D.add e (total D (ls.map Prod.snd)) := by
  induction xs with
  | nil => exact ⟨[], D.zero, 0, by simp, D.pZero, by simp, by simp, (D.left _).symm⟩
  | cons x xs ih =>
    obtain ⟨ls,e,f,hl,he,hz,hf,hs⟩ := ih (fun y hy => ok y (List.mem_cons_of_mem _ hy))
    rcases ok x (by simp) with ⟨i,h⟩ | h
    · refine ⟨(i,x)::ls,e,f,?_,he,hz,?_,?_⟩
      · intro p hp
        rcases List.mem_cons.mp hp with rfl | hp
        · exact h
        · exact hl p hp
      · simp only [List.length_cons]; omega
      · simp only [total, List.map_cons, hs]; exact D.exchange _ _ _
    · refine ⟨ls,D.add x e,1,hl,D.pAdd x e h he,by simp,?_,?_⟩
      · simp only [List.length_cons]; omega
      · rw [total, hs, D.assoc]

-- For a fixed pencil value, local terms project to at most one block. A surviving
-- exceptional term has one label too: distinct coefficient spans intersect trivially.
structure Certificate (t : V) (weight : Nat → Nat) where
  project : V → Nat → V → V
  tag : V → Nat
  atom : V → Prop
  linZero : ∀ e i, project e i D.zero = D.zero
  linAdd : ∀ e i x y, project e i (D.add x y) = D.add (project e i x) (project e i y)
  block : ∀ e k x, D.pencil e → D.localAt k x →
    atom (project e k x) ∧ ∀ i, k ≠ i → project e i x = D.zero
  exceptional : ∀ e, D.pencil e → atom (project e (tag e) e) ∧
    ∀ i, tag e ≠ i → project e i e = D.zero
  flatten : ∀ e i ys, D.pencil e → (∀ y ∈ ys, atom y) →
    total D ys = project e i t → weight i ≤ ys.length

variable {t : V} {weight : Nat → Nat} (C : Certificate D t weight)

def hits (k : Nat) (ls : List (Nat × V)) := (ls.filter (fun p => p.1 == k)).length

theorem account (e : V) (ls : List (Nat × V))
    (valid : ∀ p ∈ ls, C.atom (C.project e p.1 p.2) ∧
      ∀ i, p.1 ≠ i → C.project e i p.2 = D.zero) (i : Nat) :
    ∃ ys, (∀ y ∈ ys, C.atom y) ∧ ys.length = hits i ls ∧
      total D ys = C.project e i (total D (ls.map Prod.snd)) := by
  induction ls with
  | nil => exact ⟨[],by simp,rfl,(C.linZero _ _).symm⟩
  | cons p ps ih =>
    obtain ⟨ys,a,b,c⟩ := ih (fun q h => valid q (List.mem_cons_of_mem _ h))
    obtain ⟨ha,hz⟩ := valid p (by simp)
    by_cases eq : p.1 = i
    · subst i
      refine ⟨C.project e p.1 p.2 :: ys,?_,?_,?_⟩
      · intro y h
        rcases List.mem_cons.mp h with rfl | h
        · exact ha
        · exact a _ h
      · simp [hits,b]
      · simp only [total,List.map_cons,C.linAdd,c]
    · refine ⟨ys,a,?_,?_⟩
      · simp [hits,eq,b]
      · simp only [List.map_cons,total,C.linAdd,hz _ eq,D.left,c]

-- Counting disjoint labels, with no assumption that all labels occur.
theorem budget (ls : List (Nat × V)) (indices : List Nat) (nd : indices.Nodup) :
    (indices.map (fun i => hits (V := V) i ls)).sum ≤ ls.length := by
  induction ls with
  | nil =>
    have zeros (js : List Nat) : (js.map (fun _ => (0 : Nat))).sum = 0 := by
      induction js with
      | nil => rfl
      | cons i rest ih => simp only [List.map_cons, List.sum_cons, ih, Nat.zero_add]
    simp [hits, zeros]
  | cons p ps ih =>
    have step (js : List Nat) (h : js.Nodup) :
        (js.map (fun i => hits i (p::ps))).sum =
        (js.map (fun i => hits i ps)).sum + (if p.1 ∈ js then 1 else 0) := by
      induction js with
      | nil => simp
      | cons j js inner =>
        obtain ⟨notin,tail⟩ := List.nodup_cons.mp h
        simp only [List.map_cons, List.sum_cons, inner tail]
        by_cases eq : p.1 = j
        · subst j; simp [hits,notin]; omega
        · simp [hits,eq]; split <;> omega
    rw [step indices nd, List.length_cons]
    split <;> omega

theorem bound (indices : List Nat) (nd : indices.Nodup) (xs : List V)
    (ok : ∀ x ∈ xs, Allowed D x) (eq : total D xs = t) (cert : Certificate D t weight) :
    (indices.map weight).sum ≤ xs.length := by
  obtain ⟨ls,e,f,hl,he,hz,hf,hs⟩ := collapse D xs ok
  have pack : ∃ zs : List (Nat × V), zs.length ≤ xs.length ∧
      total D (zs.map Prod.snd) = t ∧ ∀ p ∈ zs, cert.atom (cert.project e p.1 p.2) ∧
        ∀ i, p.1 ≠ i → cert.project e i p.2 = D.zero := by
    by_cases h : f = 0
    · refine ⟨ls,by omega,?_,fun p hp => cert.block _ _ _ he (hl p hp)⟩
      rw [hz h,D.left] at hs
      exact hs.symm.trans eq
    · refine ⟨(cert.tag e,e)::ls,?_,hs.symm.trans eq,?_⟩
      · simp only [List.length_cons]; omega
      · intro p hp
        rcases List.mem_cons.mp hp with rfl | hp
        · exact cert.exceptional e he
        · exact cert.block _ _ _ he (hl p hp)
  obtain ⟨zs,len,rep,valid⟩ := pack
  have point (i : Nat) : weight i ≤ hits i zs := by
    obtain ⟨ys,a,b,c⟩ := account D cert e zs valid i
    rw [rep] at c
    rw [← b]; exact cert.flatten e i ys he a c
  have mono (js : List Nat) : (js.map weight).sum ≤ (js.map (fun i => hits i zs)).sum := by
    induction js with
    | nil => exact Nat.le_refl _
    | cons j js ih => simp only [List.map_cons,List.sum_cons]; exact Nat.add_le_add (point j) ih
  exact Nat.le_trans (mono indices) (Nat.le_trans (budget zs indices nd) len)

def lilleWeight (i : Nat) :=
  if i = 32 ∨ i = 36 then 3 else if i = 6 ∨ i = 11 ∨ i = 35 ∨ i = 49 then 2
  else if i < 50 then 1 else 0

theorem lille (xs : List V) (ok : ∀ x ∈ xs, Allowed D x) (eq : total D xs = t)
    (cert : Certificate D t lilleWeight) : 58 ≤ xs.length := by
  have h := bound D (List.range 50) (by decide) xs ok eq cert
  have w : ((List.range 50).map lilleWeight).sum = 58 := by decide
  rwa [w] at h

#print axioms Barrier.lille
end Barrier
