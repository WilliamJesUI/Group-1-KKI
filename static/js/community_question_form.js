const questionForm = document.getElementById('question-form');
const CREATE_QUESTION_ENDPOINT = questionForm.dataset.endpoint;

async function createQuestion(event) {
    event.preventDefault();

    const submitButton = questionForm.querySelector('button[type="submit"]');
    submitButton.disabled = true;

    try {
            const response = await fetch(CREATE_QUESTION_ENDPOINT, {
                method: 'POST',
                headers: { 'X-CSRFToken': getCookie('csrftoken') },
                body: new FormData(questionForm),
            });
            const result = await response.json().catch(() => ({}));

            if (!response.ok) {
                showToast('Could not post question', result.message || 'Please try again.', 'error');
                return;
            }

            showToast('Question posted', 'It is now live in the community.');
            questionForm.reset();
<<<<<<< HEAD
            document.getElementById('ask-question-modal').hidePopover();

            // Only count it once the server said it worked
            const countCard = document.getElementById('questions-asked-card');
            countCard.textContent = Number(countCard.textContent) + 1;
            if (window.reloadQuestionCards) {
                window.reloadQuestionCards();
                if (window.refreshPopularPlants) {
                    window.refreshPopularPlants();
                }
            }
    } catch (error) {
        console.error('Error creating question:', error);
        showToast('Network error', 'Please check your connection and try again.', 'error');
    } finally {
        submitButton.disabled = false;
=======
            if (window.reloadQuestionCards) {
                window.reloadQuestionCards();
            }
    } catch (error) {
        console.error('Error creating question:', error);
    } finally {
        submitButton.disabled = false;
        window.reloadQuestionCards();
        window.refreshPopularPlants()
        document.getElementById('ask-question-modal').hidePopover();
        
        const n = Number(document.getElementById('questions-asked-card').innerHTML);
        document.getElementById('questions-asked-card').innerHTML = n + 1; 
>>>>>>> f805ebd8c86fe4dec50bdc09a9154d4fae159c3b
    }
}

if (questionForm){
    questionForm.addEventListener('submit', createQuestion);
}

