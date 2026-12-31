// Independent matrix-unit evaluator for brent-v1. No shared parser, floats or random primes.
#include <algorithm>
#include <array>
#include <cstdint>
#include <fstream>
#include <iostream>
#include <set>
#include <sstream>
#include <stdexcept>
#include <string>
#include <vector>

using Int = std::int64_t;
using namespace std;

static void require(bool ok, const char* what) {
    if (!ok) throw invalid_argument(what);
}

static void decimal(const string& s, size_t limit) {
    require(!s.empty() && s.size() <= limit && (s.size() == 1 || s[0] != '0')
            && s.find_first_not_of("0123456789") == string::npos, "decimal");
}

static int positive(const string& s, int bound) {
    decimal(s, 10);
    Int v = stoll(s);
    require(v > 0 && v <= bound, "out of range");
    return int(v);
}

static bool prime(Int p) {
    if (p < 2) return false;
    for (Int i = 2; i*i <= p; ++i) if (p%i == 0) return false;
    return true;
}

static Int residue(const string& digits, Int p) {
    Int r = 0;
    for (char c : digits) r = (10*r + c-'0') % p;
    return r;
}

static Int inverse(Int d, Int p) {
    require(d != 0, "nonunit denominator");
    Int result = 1;
    for (Int k = p-2; k; k >>= 1) {
        if (k & 1) result = result*d%p;
        d = d*d%p;
    }
    return result;
}

struct Coeff {
    string a, b;
    bool negative;
    Coeff(string s, bool integers) {
        negative = !s.empty() && s.front() == '-';
        if (negative) s.erase(0, 1);
        size_t slash = s.find('/');
        require(!integers || slash == string::npos, "fraction in Z");
        a = s.substr(0, slash);
        b = slash == string::npos ? "1" : s.substr(slash+1);
        decimal(a, 128);
        decimal(b, 128);
        require(b != "0", "zero denominator");
    }
    Int mod(Int p) const {
        Int x = residue(a, p);
        if (b != "1") x = x*inverse(residue(b, p), p)%p;
        return negative && x ? p-x : x;
    }
};

using Term = array<vector<Coeff>, 3>;

// Evaluate (E_ij, E_hk) through the algorithm, then compare its entire output
// to the matrix product. All residues are less than 2^31, products fit int64.
static bool evaluate(int m, int n, int p, const vector<Term>& terms, Int mod) {
    vector<array<vector<Int>, 3>> factors(terms.size());
    for (size_t t = 0; t < terms.size(); ++t)
        for (int f = 0; f < 3; ++f)
            for (const auto& c : terms[t][f]) factors[t][f].push_back(c.mod(mod));
    for (int i = 0; i < m; ++i) for (int j = 0; j < n; ++j)
        for (int h = 0; h < n; ++h) for (int k = 0; k < p; ++k) {
            vector<Int> output(m*p);
            for (const auto& term : factors) {
                Int value = term[0][i*n+j]*term[1][h*p+k]%mod;
                if (value == 0) continue;
                for (int c = 0; c < m*p; ++c)
                    output[c] = (output[c] + value*term[2][c])%mod;
            }
            for (int a = 0; a < m; ++a) for (int b = 0; b < p; ++b) {
                if (output[a*p+b] != (j == h && a == i && b == k)) {
                    cerr << "MISMATCH basis " << i << ',' << j << " x " << h << ',' << k
                         << ", output " << a << ',' << b << " mod " << mod << '\n';
                    return false;
                }
            }
        }
    return true;
}

static int run(int argc, char** argv) {
    require(argc == 7, "FILE m n p r Z|Q|Fprime");
    ifstream file(argv[1], ios::binary | ios::ate);
    require(file && file.tellg() <= 4194304, "input size or open");
    file.seekg(0);
    auto line = [&file]() {
        string s;
        require(bool(getline(file, s)), "missing line");
        for (unsigned char c : s)
            require((c >= 32 && c <= 126) || c == '\t' || c == '\r', "encoding");
        return s;
    };
    istringstream header(line());
    string word;
    require((header >> word) && word == "brent-v1", "format");
    for (int i = 2; i <= 6; ++i)
        require((header >> word) && word == argv[i], "unexpected metadata");
    require(!(header >> word), "trailing metadata");
    int m = positive(argv[2], 16), n = positive(argv[3], 16), p = positive(argv[4], 16);
    int r = positive(argv[5], 512);
    require(m*n*p <= 512, "volume");
    string ring = argv[6];
    Int field = 0;
    if (ring != "Z" && ring != "Q") {
        require(ring.size() >= 2 && ring[0] == 'F', "domain");
        field = positive(ring.substr(1), 2147483647);
        require(prime(field), "composite modulus");
    }
    vector<Term> terms(r);
    set<string> denominators;
    size_t digits = 1, den_digits = 0;
    const int lengths[] = {m*n, n*p, m*p};
    for (auto& term : terms) {
        string row = line();
        require(count(row.begin(), row.end(), '|') == 2, "triple");
        istringstream parts(row);
        for (int f = 0; f < 3; ++f) {
            string part;
            require(bool(getline(parts, part, '|')), "missing factor");
            istringstream values(part);
            bool nonzero = false;
            for (int i = 0; i < lengths[f]; ++i) {
                require(bool(values >> word), "short factor");
                Coeff c(word, ring == "Z");
                nonzero |= field ? c.mod(field) != 0 : c.a != "0";
                digits = max(digits, c.a.size());
                if (!field && c.b != "1" && denominators.insert(c.b).second)
                    den_digits += c.b.size();
                require(den_digits <= 1024, "denominator budget");
                term[f].push_back(c);
            }
            require(nonzero && !(values >> word), "zero or long factor");
        }
    }
    require(file.peek() == EOF && !file.bad(), "trailing data or read error");

    // For Z,Q let D be the product of all DISTINCT written denominators.
    // Each D^3 * residual is integral with absolute value strictly below
    // (r+1)*(10^digits D)^3 <= 10^(3+3*(digits+den_digits)). Each tested
    // distinct prime exceeds 10^9 and avoids D. Their product exceeds the
    // bound: simultaneous zero implies integer zero, not a probable check.
    size_t rounds = field ? 1 : (3 + 3*(digits + den_digits) + 8)/9;
    Int q = field ? field : 1000000000;
    for (size_t pass = 0; pass < rounds; ++pass) {
        if (!field) {
            do {
                ++q;
                require(q <= 2147483647, "prime budget");
            } while (!prime(q) || any_of(denominators.begin(), denominators.end(),
                       [q](const string& d) {return residue(d, q) == 0;}));
        }
        if (!evaluate(m, n, p, terms, q)) return 1;
    }
    cout << "OK " << (m*n*p)*(m*n*p) << ' ' << rounds << '\n';
    return 0;
}

int main(int argc, char** argv) {
    try { return run(argc, argv); }
    catch (const exception& e) { cerr << "INVALID " << e.what() << '\n'; return 2; }
}
