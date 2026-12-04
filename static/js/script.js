// static/js/script.js

document.addEventListener("DOMContentLoaded", function() {
    // 1. Sidebar Toggle Functionality (Fixed & Safe)
    const sidebarToggle = document.getElementById('sidebar-toggle');
    const sidebar = document.getElementById('sidebar');
    
    if (sidebarToggle && sidebar) {
        sidebarToggle.addEventListener('click', function() {
            sidebar.classList.toggle('collapsed');
        });
    }

    // 2. Password Visibility Toggle (For Auth Pages)
    const toggleBtn = document.getElementById('togglePassword');
    
    if (toggleBtn) {
        toggleBtn.addEventListener('click', function () {
            const passwordInput = document.querySelector('.password-container input');
            
            if (passwordInput && passwordInput.type === 'password') {
                passwordInput.type = 'text';
                toggleBtn.classList.remove('fa-eye');
                toggleBtn.classList.add('fa-eye-slash');
            } else if (passwordInput) {
                passwordInput.type = 'password';
                toggleBtn.classList.remove('fa-eye-slash');
                toggleBtn.classList.add('fa-eye');
            }
        });
    }

    // 3. Unified Bulk Delete Functionality (For All List Pages: Students, Teachers, Classes, etc.)
    const selectAll = document.getElementById('selectAll');
    const checkboxes = document.querySelectorAll('.row-checkbox, .student-checkbox, .teacher-checkbox');
    const bulkDeleteBtn = document.getElementById('bulkDeleteBtn');

    function toggleBulkBtn() {
        if (!bulkDeleteBtn) return;
        const checkedCount = document.querySelectorAll('.row-checkbox:checked, .student-checkbox:checked, .teacher-checkbox:checked').length;
        if (checkedCount > 0) {
            bulkDeleteBtn.classList.remove('d-none');
        } else {
            bulkDeleteBtn.classList.add('d-none');
        }
    }

    if (selectAll) {
        selectAll.addEventListener('change', function() {
            checkboxes.forEach(cb => {
                cb.checked = selectAll.checked;
            });
            toggleBulkBtn();
        });
    }

    checkboxes.forEach(cb => {
        cb.addEventListener('change', toggleBulkBtn);
    });
});


document.addEventListener("DOMContentLoaded", function() {
        const subjectSelect = document.getElementById("{{ form.subject_allocation.id_for_label }}");
        const groupSelect = document.getElementById("{{ form.study_group.id_for_label }}");

        function enforceSingleSelection() {
            if (subjectSelect.value) {
                groupSelect.disabled = true;
                groupSelect.value = "";
            } else {
                groupSelect.disabled = false;
            }
            
            if (groupSelect.value) {
                subjectSelect.disabled = true;
                subjectSelect.value = "";
            } else {
                subjectSelect.disabled = false;
            }
        }

        subjectSelect.addEventListener("change", enforceSingleSelection);
        groupSelect.addEventListener("change", enforceSingleSelection);
        enforceSingleSelection();
    });



document.addEventListener("DOMContentLoaded", function() {
    const targetTypeSelect = document.getElementById("target_type_select");
    const targetIdWrapper = document.getElementById("target_id_wrapper");
    const targetIdInput = document.getElementById("id_target_id");
    const targetIdField = document.getElementById("target_id_field");

    const requiresId = ['CLASS', 'CLASS_SECTION', 'STUDENT', 'TEACHER', 'CLASS_TEACHERS', 'CLASS_TEACHER_ONLY'];

    targetTypeSelect.addEventListener("change", function() {
        if (requiresId.includes(this.value)) {
            targetIdWrapper.classList.remove("d-none");
        } else {
            targetIdWrapper.classList.add("d-none");
            targetIdInput.value = "";
            targetIdField.value = "";
        }
    });

    targetIdField.addEventListener("input", function() {
        targetIdInput.value = this.value;
    });
});





document.addEventListener("DOMContentLoaded", function() {
    // Django ki field IDs uthao
    const targetTypeSelect = document.querySelector('select[name="target_type"]');
    const targetIdInput = document.querySelector('input[name="target_id"]');
    
    const dropdowns = {
        'CLASS': document.getElementById('class_dropdown'),
        'CLASS_TEACHERS': document.getElementById('class_dropdown'),
        'CLASS_SECTION': document.getElementById('section_dropdown'),
        'CLASS_TEACHER_ONLY': document.getElementById('section_dropdown'),
        'TEACHER': document.getElementById('teacher_dropdown'),
        'STUDENT': document.getElementById('student_dropdown')
    };

    function updateDropdowns() {
        if(!targetTypeSelect) return;
        
        let container = document.getElementById('dynamic_dropdowns_container');
        let selectedType = targetTypeSelect.value;
        let activeDropdown = dropdowns[selectedType];

        // Pehle sab hide karo
        container.classList.remove('d-none');
        Object.values(dropdowns).forEach(dd => {
            if (dd) dd.classList.add('d-none');
        });

        // Jo select hua hai usey show karo
        if (activeDropdown) {
            activeDropdown.classList.remove('d-none');
            // Agar edit kar rahe hain toh pehle se save ID dropdown mein select karwa do
            if (targetIdInput.value) {
                activeDropdown.value = targetIdInput.value;
            }
        } else {
            // Agar "ALL" type hai toh container hi hide kar do
            container.classList.add('d-none');
        }
    }

    if (targetTypeSelect) {
        targetTypeSelect.addEventListener('change', function() {
            targetIdInput.value = ""; // Nayi type select karne par purani ID hata do
            Object.values(dropdowns).forEach(dd => { if (dd) dd.value = ""; });
            updateDropdowns();
        });

        Object.values(dropdowns).forEach(dd => {
            if (dd) {
                dd.addEventListener('change', function() {
                    targetIdInput.value = this.value; // Dropdown se ID nikal kar hidden input ko do
                });
            }
        });

        // Page load (Edit) hone par automatically check karo konsa open karna hai
        updateDropdowns();
    }
});

// ==========================================
// 5. Admin Dashboard Chart.js Initialization
// ==========================================
document.addEventListener("DOMContentLoaded", function() {
    const classChartElem = document.getElementById('classDistributionChart');
    const feeChartElem = document.getElementById('feeStatusChart');

    // Yeh check lagaya hai taake doosre pages par error na aaye jahan charts na hon
    if (classChartElem && feeChartElem) {
        const classLabelsElem = document.getElementById('chart-class-labels');
        const classDataElem = document.getElementById('chart-class-data');
        const feeDataElem = document.getElementById('chart-fee-data');

        // 1. Class Wise Bar Chart
        if (classLabelsElem && classDataElem) {
            const classLabels = JSON.parse(classLabelsElem.textContent);
            const classData = JSON.parse(classDataElem.textContent);

            new Chart(classChartElem.getContext('2d'), {
                type: 'bar',
                data: {
                    labels: classLabels,
                    datasets: [{
                        label: 'Enrolled Students',
                        data: classData,
                        backgroundColor: 'rgba(79, 70, 229, 0.85)',
                        borderRadius: 6,
                    }]
                },
                options: {
                    responsive: true,
                    maintainAspectRatio: false,
                    plugins: { legend: { display: false } },
                    scales: {
                        y: { beginAtZero: true, grid: { color: '#f3f4f6' } },
                        x: { grid: { display: false } }
                    }
                }
            });
        }

        // 2. Fee Doughnut Chart
        if (feeDataElem) {
            const feeData = JSON.parse(feeDataElem.textContent);

            new Chart(feeChartElem.getContext('2d'), {
                type: 'doughnut',
                data: {
                    labels: ['Paid', 'Unpaid', 'Late'],
                    datasets: [{
                        data: feeData,
                        backgroundColor: ['#10b981', '#ef4444', '#f59e0b'],
                    }]
                },
                options: {
                    responsive: true,
                    maintainAspectRatio: false,
                    plugins: {
                        legend: { position: 'bottom', labels: { boxWidth: 12 } }
                    }
                }
            });
        }
    }
});



// ==========================================
// Quick Attendance Bulk Selection Utility
// ==========================================
function markAll(status) {
    document.querySelectorAll(`input[value="${status}"]`).forEach(el => {
        el.checked = true;
    });
}


document.addEventListener('DOMContentLoaded', function() {
        const targetTypeSelect = document.getElementById('target_type_select');
        const sectionDropdown = document.getElementById('section_dropdown');
        const studentDropdown = document.getElementById('student_dropdown');
        const targetIdInput = document.getElementById('target_id_input');

        function updateDropdowns() {
            const val = targetTypeSelect.value;
            sectionDropdown.classList.add('d-none');
            studentDropdown.classList.add('d-none');

            if (val === 'CLASS_SECTION') {
                sectionDropdown.classList.remove('d-none');
                targetIdInput.value = sectionDropdown.value;
            } else if (val === 'STUDENT') {
                studentDropdown.classList.remove('d-none');
                targetIdInput.value = studentDropdown.value;
            }
        }

        targetTypeSelect.addEventListener('change', updateDropdowns);
        sectionDropdown.addEventListener('change', function() { targetIdInput.value = this.value; });
        studentDropdown.addEventListener('change', function() { targetIdInput.value = this.value; });
        updateDropdowns();
    });



(function() {
    const endTimeMs = new Date("{{ end_time_iso }}").getTime();
    const badge = document.getElementById("quiz-countdown");
    const form = document.getElementById("student-quiz-form");

    function updateTimer() {
        const diff = endTimeMs - Date.now();
        if (diff <= 0) {
            if (badge) badge.textContent = "Time Expired — Closing...";
            if (form) form.submit();
            return;
        }
        const mins = Math.floor(diff / 60000);
        const secs = Math.floor((diff % 60000) / 1000);
        if (badge) {
            badge.textContent = `Time Left: ${mins}m ${secs < 10 ? '0' : ''}${secs}s`;
        }
    }
    updateTimer();
    setInterval(updateTimer, 1000);
})();