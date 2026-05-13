// SAMPLE C++ file with intentional security and quality issues
// Used for demo purposes by the Code Quality Analyzer

#include <iostream>
#include <string>
#include <cstring>
#include <cstdlib>
using namespace std;  // Bad practice in headers!

// SECURITY: Buffer overflow vulnerability
void processInput(char* input) {
    char buffer[64];
    strcpy(buffer, input);   // No bounds check! Buffer overflow!
    cout << "Processing: " << buffer << endl;
}

// SECURITY: gets() - infamous buffer overflow function
void readLine() {
    char line[256];
    gets(line);  // CVE - gets() is so dangerous it was removed from C11!
    printf("Read: %s\n", line);
}

// SECURITY: sprintf without bounds
void formatMessage(const char* user_input) {
    char msg[128];
    sprintf(msg, "Hello: %s", user_input);  // Buffer overflow if user_input > 120 chars!
}

// ERROR: Memory leak - malloc without NULL check
void allocateMemory(int size) {
    int* data = (int*)malloc(size * sizeof(int));
    // No NULL check! Will crash if malloc returns NULL
    for (int i = 0; i < size; i++) {
        data[i] = i * 2;
    }
    // Missing: free(data)!  Memory leak!
}

// ERROR: Use after free
void useAfterFree() {
    int* ptr = new int(42);
    cout << "Value: " << *ptr << endl;
    delete ptr;
    // ptr is now a dangling pointer
    cout << "After delete: " << *ptr << endl;  // Undefined behavior!
    // Should: ptr = nullptr; after delete
}

// PERFORMANCE: O(n²) bubble sort instead of std::sort
void bubbleSort(int arr[], int n) {
    for (int i = 0; i < n - 1; i++) {
        for (int j = 0; j < n - i - 1; j++) {  // Nested loop: O(n²)!
            if (arr[j] > arr[j + 1]) {
                int temp = arr[j];
                arr[j] = arr[j + 1];
                arr[j + 1] = temp;
            }
        }
    }
    // Better: std::sort(arr, arr + n); // O(n log n)
}

// PERFORMANCE: Passing by value instead of const reference
string concatenate(string s1, string s2) {  // Copies both strings!
    return s1 + " " + s2;
}
// Better: string concatenate(const string& s1, const string& s2)

// ERROR: Integer overflow potential
long long factorial(int n) {
    if (n <= 1) return 1;
    return n * factorial(n - 1);  // Will overflow for n > 20!
}

// UNUSED: Dead function - never called
void debugPrintAll(int* arr, int size) {
    for (int i = 0; i < size; i++) {
        printf("arr[%d] = %d\n", i, arr[i]);
    }
}

// TODO: Implement proper error handling
int main() {
    // FIXME: These are all dangerous! Demo only!
    char bigInput[] = "This is a very long string that will overflow a 64-byte buffer easily!!!!!!!";
    processInput(bigInput);
    
    int arr[] = {5, 3, 1, 4, 2};
    bubbleSort(arr, 5);
    
    string result = concatenate("Hello", "World");
    cout << result << endl;
    
    allocateMemory(100);  // Memory leak!
    
    return 0;
}
